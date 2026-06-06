"""PDF ingestion pipeline: load → chunk → embed → store in ChromaDB."""
import os
import glob
from pathlib import Path
from typing import List
from pypdf import PdfReader
from langchain.text_splitter import RecursiveCharacterTextSplitter
import chromadb
from app.core.config import get_settings
from app.rag.embeddings import embed_texts
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64


def get_chroma_client() -> chromadb.HttpClient:
    return chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)


def extract_text_from_pdf(pdf_path: str) -> str:
    reader = PdfReader(pdf_path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def chunk_text(text: str, source: str) -> List[dict]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    return [
        {"text": chunk, "source": source, "chunk_index": i}
        for i, chunk in enumerate(chunks)
        if chunk.strip()
    ]


def ingest_pdfs(pdf_dir: str = "data/pdfs") -> int:
    client = get_chroma_client()
    collection = client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )

    pdf_files = glob.glob(os.path.join(pdf_dir, "**/*.pdf"), recursive=True)
    if not pdf_files:
        logger.warning("no_pdfs_found", dir=pdf_dir)
        return 0

    total_chunks = 0
    for pdf_path in pdf_files:
        source = Path(pdf_path).stem
        logger.info("ingesting_pdf", file=pdf_path)

        text = extract_text_from_pdf(pdf_path)
        chunks = chunk_text(text, source)

        batch_size = 128
        for i in range(0, len(chunks), batch_size):
            batch = chunks[i : i + batch_size]
            texts = [c["text"] for c in batch]
            embeddings = embed_texts(texts)
            ids = [f"{source}_{c['chunk_index']}" for c in batch]
            metadatas = [{"source": c["source"], "chunk_index": c["chunk_index"]} for c in batch]

            collection.upsert(
                documents=texts,
                embeddings=embeddings,
                ids=ids,
                metadatas=metadatas,
            )
            total_chunks += len(batch)

        logger.info("pdf_ingested", file=pdf_path, chunks=len(chunks))

    logger.info("ingestion_complete", total_chunks=total_chunks)
    return total_chunks


if __name__ == "__main__":
    n = ingest_pdfs()
    print(f"Ingested {n} chunks")
