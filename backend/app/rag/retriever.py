"""Hybrid retrieval: dense (ChromaDB local) + sparse (BM25) with cross-encoder reranking."""
from typing import List, Dict, Any
from pathlib import Path
import chromadb
from rank_bm25 import BM25Okapi
from app.core.config import get_settings
from app.rag.embeddings import embed_query
from app.rag.reranker import rerank
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

TOP_K_DENSE = 20
TOP_K_SPARSE = 20
TOP_K_FINAL = 5

CHROMA_LOCAL_DIR = Path(__file__).parent.parent.parent / "data" / "chroma_db"


def get_collection():
    CHROMA_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_LOCAL_DIR))
    return client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )


def dense_retrieve(query: str, k: int = TOP_K_DENSE) -> List[Dict[str, Any]]:
    collection = get_collection()
    q_emb = embed_query(query)
    results = collection.query(
        query_embeddings=[q_emb],
        n_results=min(k, collection.count() or 1),
        include=["documents", "metadatas", "distances"],
    )
    docs = []
    for doc, meta, dist in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0],
    ):
        docs.append({"text": doc, "source": meta.get("source", ""), "score": 1 - dist})
    return docs


def sparse_retrieve(query: str, all_docs: List[str], k: int = TOP_K_SPARSE) -> List[int]:
    tokenized_corpus = [d.split() for d in all_docs]
    bm25 = BM25Okapi(tokenized_corpus)
    scores = bm25.get_scores(query.split())
    top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
    return top_indices


def hybrid_retrieve(query: str, k: int = TOP_K_FINAL) -> List[Dict[str, Any]]:
    dense_docs = dense_retrieve(query, TOP_K_DENSE)
    if not dense_docs:
        return []

    all_texts = [d["text"] for d in dense_docs]
    sparse_indices = sparse_retrieve(query, all_texts, TOP_K_SPARSE)

    # Union of both sets, deduplicated
    seen = set()
    candidates = []
    for idx in sparse_indices:
        text = all_texts[idx]
        if text not in seen:
            seen.add(text)
            candidates.append(dense_docs[idx])
    for doc in dense_docs:
        if doc["text"] not in seen:
            seen.add(doc["text"])
            candidates.append(doc)

    reranked = rerank(query, [c["text"] for c in candidates], top_k=k)
    final = []
    for item in reranked:
        idx = item["index"]
        final.append({**candidates[idx], "rerank_score": item["score"]})
    return final
