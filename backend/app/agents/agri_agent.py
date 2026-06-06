"""
AgriAgent — LangGraph-powered agricultural assistant.

Graph topology:
  User Input → router → [rag_node | weather_node | market_node | vision_node] → synthesizer
"""
from __future__ import annotations

import json
from typing import Annotated, Any, TypedDict, Literal

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool as lc_tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from app.tools.weather_tool import get_weather_data
from app.tools.market_tool import get_market_prices
from app.tools.rag_tool import query_knowledge_base
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

llm = ChatAnthropic(
    model="claude-sonnet-4-6",
    anthropic_api_key=settings.anthropic_api_key,
    temperature=0.3,
    max_tokens=2048,
)


# ── State ──────────────────────────────────────────────────────────────────────

class AgriState(TypedDict):
    messages: Annotated[list, add_messages]
    farmer_context: dict[str, Any]
    tool_results: dict[str, Any]
    route: str


# ── Tool definitions ───────────────────────────────────────────────────────────

@lc_tool
async def weather_tool(location: str) -> str:
    """Get current weather and spray advisory for a location."""
    result = await get_weather_data(location)
    return json.dumps(result, indent=2)


@lc_tool
async def market_tool(crop: str, state: str = "") -> str:
    """Get current mandi/market prices for a crop."""
    result = await get_market_prices(crop, state)
    return json.dumps(result, indent=2)


@lc_tool
async def rag_tool(question: str, crop: str = "") -> str:
    """Search agricultural knowledge base (ICAR/KVK) for expert advice."""
    result = await query_knowledge_base(question, crop)
    return json.dumps(result, indent=2)


TOOLS = [weather_tool, market_tool, rag_tool]
LLM_WITH_TOOLS = llm.bind_tools(TOOLS)
TOOL_MAP = {t.name: t for t in TOOLS}


# ── System prompt ──────────────────────────────────────────────────────────────

def build_system_prompt(farmer_context: dict) -> str:
    ctx_lines = []
    if farmer_context.get("farmer_name"):
        ctx_lines.append(f"Farmer name: {farmer_context['farmer_name']}")
    if farmer_context.get("location"):
        ctx_lines.append(f"Location: {farmer_context['location']}")
    if farmer_context.get("crops"):
        crops_str = ", ".join(
            f"{c['crop']} ({c['area_acres']} acres)" if c.get("area_acres") else c["crop"]
            for c in farmer_context["crops"]
        )
        ctx_lines.append(f"Crops: {crops_str}")

    context_block = "\n".join(ctx_lines) if ctx_lines else "No profile yet."

    return f"""You are AgriAgent, an expert agricultural AI assistant for Indian farmers.

FARMER PROFILE:
{context_block}

CAPABILITIES:
- Answer farming questions using ICAR/KVK knowledge base (use rag_tool)
- Check weather and advise on spray windows (use weather_tool)
- Look up current mandi prices (use market_tool)

GUIDELINES:
- Always use the farmer's crop context when calling tools if known
- Give practical, actionable advice in simple language
- When unsure, recommend consulting the local KVK (Krishi Vigyan Kendra)
- Cite sources when providing information from the knowledge base
- For pesticide/spray questions, always check weather first
"""


# ── Nodes ──────────────────────────────────────────────────────────────────────

async def agent_node(state: AgriState) -> AgriState:
    """Main LLM node: decides which tools to call."""
    system = SystemMessage(content=build_system_prompt(state.get("farmer_context", {})))
    messages = [system] + state["messages"]

    response = await LLM_WITH_TOOLS.ainvoke(messages)
    return {"messages": [response]}


async def tool_executor_node(state: AgriState) -> AgriState:
    """Execute all tool calls from the last AI message."""
    last_msg = state["messages"][-1]
    tool_messages = []

    for tool_call in last_msg.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_id = tool_call["id"]

        logger.info("executing_tool", tool=tool_name, args=tool_args)

        if tool_name in TOOL_MAP:
            try:
                result = await TOOL_MAP[tool_name].ainvoke(tool_args)
            except Exception as e:
                result = json.dumps({"error": str(e)})
        else:
            result = json.dumps({"error": f"Unknown tool: {tool_name}"})

        tool_messages.append(ToolMessage(content=result, tool_call_id=tool_id))

    return {"messages": tool_messages}


def should_continue(state: AgriState) -> Literal["tools", "__end__"]:
    last_msg = state["messages"][-1]
    if hasattr(last_msg, "tool_calls") and last_msg.tool_calls:
        return "tools"
    return "__end__"


# ── Graph ──────────────────────────────────────────────────────────────────────

def build_graph() -> StateGraph:
    graph = StateGraph(AgriState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_executor_node)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue)
    graph.add_edge("tools", "agent")

    return graph.compile()


_compiled_graph = None


def get_agent():
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph


async def run_agent(
    user_message: str,
    farmer_context: dict,
    conversation_history: list[dict],
) -> dict[str, Any]:
    """Run one turn of the agent and return response + tool calls."""
    agent = get_agent()

    history_messages = []
    for msg in conversation_history[-10:]:
        if msg["role"] == "user":
            history_messages.append(HumanMessage(content=msg["content"]))
        else:
            history_messages.append(AIMessage(content=msg["content"]))

    initial_state: AgriState = {
        "messages": history_messages + [HumanMessage(content=user_message)],
        "farmer_context": farmer_context,
        "tool_results": {},
        "route": "",
    }

    final_state = await agent.ainvoke(initial_state)
    last_ai = next(
        (m for m in reversed(final_state["messages"]) if isinstance(m, AIMessage)),
        None,
    )

    tool_calls_used = []
    for msg in final_state["messages"]:
        if isinstance(msg, AIMessage) and hasattr(msg, "tool_calls"):
            for tc in msg.tool_calls:
                tool_calls_used.append({"tool": tc["name"], "args": tc["args"]})

    return {
        "response": last_ai.content if last_ai else "I could not generate a response.",
        "tool_calls": tool_calls_used,
    }
