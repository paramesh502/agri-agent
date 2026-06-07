"""Cross-encoder reranking using FlashRank (fast, no GPU needed)."""
from typing import List, Dict, Any
from flashrank import Ranker, RerankRequest
from app.core.logging import get_logger

logger = get_logger(__name__)

_ranker: Ranker | None = None


def get_ranker() -> Ranker:
    global _ranker
    if _ranker is None:
        logger.info("loading_reranker")
        _ranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2")
    return _ranker


def rerank(query: str, passages: List[str], top_k: int = 5) -> List[Dict[str, Any]]:
    if not passages:
        return []
    ranker = get_ranker()
    request = RerankRequest(query=query, passages=[{"text": p} for p in passages])
    results = ranker.rerank(request)
    # Build index from text match since new flashrank drops the index field
    text_to_idx = {p: i for i, p in enumerate(passages)}
    output = []
    for r in results[:top_k]:
        text = r["text"]
        output.append({
            "index": text_to_idx.get(text, 0),
            "score": float(r["score"]),
            "text": text,
        })
    return output
