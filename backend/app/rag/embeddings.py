from sentence_transformers import SentenceTransformer
from typing import List
import numpy as np
from app.core.logging import get_logger

logger = get_logger(__name__)

# BGE-large: best-in-class open embeddings for retrieval
MODEL_NAME = "BAAI/bge-large-en-v1.5"

# Per the BGE v1.5 model card, queries get this instruction and passages get none.
# (Earlier versions put the query instruction on passages and used a non-standard
# one for queries, so stored vectors must be rebuilt: python -m app.rag.ingest.)
QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info("loading_embedding_model", model=MODEL_NAME)
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    model = get_embedding_model()
    embeddings = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return embeddings.tolist()


def embed_query(query: str) -> List[float]:
    model = get_embedding_model()
    embedding = model.encode(QUERY_INSTRUCTION + query, normalize_embeddings=True)
    return embedding.tolist()
