from sentence_transformers import SentenceTransformer
from typing import List
import numpy as np
from app.core.logging import get_logger

logger = get_logger(__name__)

# BGE-large: best-in-class open embeddings for retrieval
MODEL_NAME = "BAAI/bge-large-en-v1.5"

_model: SentenceTransformer | None = None


def get_embedding_model() -> SentenceTransformer:
    global _model
    if _model is None:
        logger.info("loading_embedding_model", model=MODEL_NAME)
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:
    model = get_embedding_model()
    # BGE requires this prefix for passage encoding
    prefixed = [f"Represent this sentence for searching relevant passages: {t}" for t in texts]
    embeddings = model.encode(prefixed, normalize_embeddings=True, show_progress_bar=False)
    return embeddings.tolist()


def embed_query(query: str) -> List[float]:
    model = get_embedding_model()
    # BGE query prefix
    prefixed = f"Represent this question for searching relevant passages: {query}"
    embedding = model.encode(prefixed, normalize_embeddings=True)
    return embedding.tolist()
