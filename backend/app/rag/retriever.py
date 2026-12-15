"""Hybrid retrieval: dense (ChromaDB) + sparse (BM25) candidates, cross-encoder reranked.

Dense and sparse retrieval each search the whole knowledge base independently, so
an exact keyword match (a pesticide name, a variety code) can be found even when
the embedding search misses it. The two candidate sets are merged and FlashRank
picks the final top-k.

The BM25 index is built once from the Chroma collection and rebuilt only when the
collection's size changes (for example after re-running ingestion).
"""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from rank_bm25 import BM25Okapi

from app.core.config import get_settings
from app.core.logging import get_logger
from app.rag.embeddings import embed_query
from app.rag.reranker import rerank

logger = get_logger(__name__)
settings = get_settings()

TOP_K_DENSE = 20
TOP_K_SPARSE = 20
TOP_K_FINAL = 5

CHROMA_LOCAL_DIR = Path(__file__).parent.parent.parent / "data" / "chroma_db"

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    """Lowercased alphanumeric tokens, so 'Tomato,' and 'tomato' match in BM25."""
    return _TOKEN_RE.findall(text.lower())


def get_collection():
    CHROMA_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_LOCAL_DIR))
    return client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


@dataclass
class SparseIndex:
    ids: list[str]
    texts: list[str]
    sources: list[str]
    bm25: BM25Okapi

    @classmethod
    def build(cls, ids: list[str], texts: list[str], sources: list[str]) -> "SparseIndex":
        return cls(ids, texts, sources, BM25Okapi([tokenize(t) for t in texts]))

    def search(self, query: str, k: int) -> list[dict[str, Any]]:
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)
        return [
            {"id": self.ids[i], "text": self.texts[i], "source": self.sources[i],
             "score": float(scores[i])}
            for i in ranked[:k]
            if scores[i] > 0
        ]


_sparse_index: SparseIndex | None = None
_sparse_size = -1
_sparse_lock = threading.Lock()


def get_sparse_index(collection) -> SparseIndex | None:
    """Return the cached BM25 index, rebuilding it if the collection changed size."""
    global _sparse_index, _sparse_size
    size = collection.count()
    if size == 0:
        return None
    with _sparse_lock:
        if _sparse_index is None or size != _sparse_size:
            data = collection.get(include=["documents", "metadatas"])
            _sparse_index = SparseIndex.build(
                ids=data["ids"],
                texts=data["documents"],
                sources=[(m or {}).get("source", "") for m in data["metadatas"]],
            )
            _sparse_size = size
            logger.info("bm25_index_built", chunks=size)
        return _sparse_index


def dense_retrieve(collection, query: str, k: int = TOP_K_DENSE) -> list[dict[str, Any]]:
    size = collection.count()
    if size == 0:
        return []
    results = collection.query(
        query_embeddings=[embed_query(query)],
        n_results=min(k, size),
        include=["documents", "metadatas", "distances"],
    )
    return [
        {"id": doc_id, "text": doc, "source": (meta or {}).get("source", ""),
         "score": 1 - dist}
        for doc_id, doc, meta, dist in zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        )
    ]


def merge_candidates(*candidate_lists: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Union of candidate lists, keeping the first occurrence of each chunk id."""
    seen: set[str] = set()
    merged = []
    for candidates in candidate_lists:
        for c in candidates:
            if c["id"] not in seen:
                seen.add(c["id"])
                merged.append(c)
    return merged


def hybrid_retrieve(query: str, k: int = TOP_K_FINAL) -> list[dict[str, Any]]:
    collection = get_collection()
    index = get_sparse_index(collection)
    if index is None:
        logger.warning("knowledge_base_empty")
        return []

    dense = dense_retrieve(collection, query, TOP_K_DENSE)
    sparse = index.search(query, TOP_K_SPARSE)
    candidates = merge_candidates(dense, sparse)

    reranked = rerank(query, [c["text"] for c in candidates], top_k=k)
    return [
        {**candidates[item["index"]], "rerank_score": item["score"]}
        for item in reranked
    ]
