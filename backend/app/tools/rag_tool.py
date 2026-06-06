"""RAG tool wrapper for the LangGraph agent."""
from typing import Any
from app.rag.retriever import hybrid_retrieve
from app.core.logging import get_logger

logger = get_logger(__name__)


async def query_knowledge_base(question: str, crop_context: str = "") -> dict[str, Any]:
    """Search agricultural knowledge base for expert advice."""
    query = f"{crop_context} {question}".strip() if crop_context else question
    logger.info("rag_query", query=query[:100])

    docs = hybrid_retrieve(query)
    if not docs:
        return {
            "answer_context": "",
            "sources": [],
            "message": "No relevant information found in knowledge base.",
        }

    context = "\n\n---\n\n".join(d["text"] for d in docs)
    sources = list({d["source"] for d in docs})

    return {
        "answer_context": context,
        "sources": sources,
        "chunks_retrieved": len(docs),
    }
