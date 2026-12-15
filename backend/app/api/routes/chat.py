from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.agents.agri_agent import run_agent
from app.core.config import get_settings
from app.core.logging import get_logger
from app.memory.farmer_memory import (
    extract_and_save_profile,
    get_farmer_context,
    save_message,
    get_conversation_history,
)

router = APIRouter(prefix="/chat", tags=["chat"])
logger = get_logger(__name__)


class ChatRequest(BaseModel):
    # 128 matches the farmers.session_id column.
    session_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., max_length=2000)


class ChatResponse(BaseModel):
    response: str
    tool_calls: list
    farmer_context: dict


@router.post("/", response_model=ChatResponse)
async def chat(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if not get_settings().gemini_api_key:
        raise HTTPException(
            status_code=503, detail="GEMINI_API_KEY is not configured on the server."
        )

    # Extract and persist any farm details from user message
    await extract_and_save_profile(req.session_id, req.message, db)

    # Load farmer context and history
    farmer_context = await get_farmer_context(req.session_id, db)
    history = await get_conversation_history(req.session_id, db)

    # Save user message
    await save_message(req.session_id, "user", req.message, db)

    # Run LangGraph agent
    try:
        result = await run_agent(req.message, farmer_context, history)
    except Exception as e:
        err = str(e)
        if "RESOURCE_EXHAUSTED" in err or "429" in err:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Gemini API quota exceeded. Please wait a minute and try again, or wait until midnight UTC for the daily quota to reset.",
            )
        # Log the details server-side; don't echo internal errors to the client.
        logger.exception("agent_failed", session_id=req.session_id)
        raise HTTPException(
            status_code=500, detail="The assistant hit an error. Please try again."
        ) from e

    # Save assistant response
    await save_message(
        req.session_id, "assistant", result["response"], db, result["tool_calls"]
    )

    return ChatResponse(
        response=result["response"],
        tool_calls=result["tool_calls"],
        farmer_context=farmer_context,
    )


@router.get("/history/{session_id}")
async def get_history(session_id: str, limit: int = 20, db: AsyncSession = Depends(get_db)):
    history = await get_conversation_history(session_id, db, limit)
    return {"session_id": session_id, "messages": history}
