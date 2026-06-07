"""PDF + TXT ingestion pipeline: load → chunk → embed → store in ChromaDB (local)."""
import os
import glob
from pathlib import Path
from typing import List
import chromadb
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.core.config import get_settings
from app.rag.embeddings import embed_texts
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64
CHROMA_LOCAL_DIR = Path(__file__).parent.parent.parent / "data" / "chroma_db"


def get_chroma_client() -> chromadb.ClientAPI:
    # Use local persistent client — no Docker needed
    CHROMA_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(CHROMA_LOCAL_DIR))


def extract_text_from_file(file_path: str) -> str:
    path = Path(file_path)
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    elif path.suffix.lower() in (".txt", ".md"):
        return path.read_text(encoding="utf-8")
    return ""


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


def ingest_pdfs(pdf_dir: str = None) -> int:
    if pdf_dir is None:
        pdf_dir = str(Path(__file__).parent.parent.parent / "data" / "pdfs")

    client = get_chroma_client()
    collection = client.get_or_create_collection(
        name=settings.chroma_collection,
        metadata={"hnsw:space": "cosine"},
    )

    patterns = ["**/*.pdf", "**/*.txt", "**/*.md"]
    all_files = []
    for pattern in patterns:
        all_files.extend(glob.glob(os.path.join(pdf_dir, pattern), recursive=True))

    if not all_files:
        logger.warning("no_files_found", dir=pdf_dir)
        return 0

    total_chunks = 0
    for file_path in all_files:
        source = Path(file_path).stem
        logger.info("ingesting_file", file=file_path)

        text = extract_text_from_file(file_path)
        if not text.strip():
            logger.warning("empty_file", file=file_path)
            continue

        chunks = chunk_text(text, source)
        batch_size = 64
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

        logger.info("file_ingested", file=file_path, chunks=len(chunks))

    logger.info("ingestion_complete", total_chunks=total_chunks)
    return total_chunks


if __name__ == "__main__":
    n = ingest_pdfs()
    print(f"Ingested {n} chunks into local ChromaDB")
