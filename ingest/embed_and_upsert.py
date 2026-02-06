"""Embed documents with local SentenceTransformer and upsert to Pinecone."""

import os
import sys
import logging
from typing import List, Dict, Optional
from uuid import uuid4

from sentence_transformers import SentenceTransformer
from pinecone import Pinecone, ServerlessSpec

from ingest.parse_docs import load_documents
from ingest.chunker import chunk_documents

logger = logging.getLogger(__name__)

# ── Embedding ─────────────────────────────────────────────────────────────────

_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
_embed_model: Optional[SentenceTransformer] = None


def _get_embed_model() -> SentenceTransformer:
    """Lazy-load embedding model (shared singleton)."""
    global _embed_model
    if _embed_model is None:
        logger.info("Loading embedding model: %s", _MODEL_NAME)
        _embed_model = SentenceTransformer(_MODEL_NAME, device="cpu")
    return _embed_model


def embed_texts(texts: List[str], batch_size: int = 32) -> List[List[float]]:
    """Embed texts using local SentenceTransformer (384-dim, normalized)."""
    model = _get_embed_model()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=True,
        convert_to_tensor=False,
        normalize_embeddings=True,  # unit vectors for cosine similarity
    )
    return [emb.tolist() for emb in embeddings]


# ── Pinecone Upsert ──────────────────────────────────────────────────────────

def upsert_vectors(
    index_name: str,
    ids: List[str],
    vectors: List[List[float]],
    metadatas: Optional[List[Dict]] = None,
    api_key: Optional[str] = None,
    environment: Optional[str] = None,
    batch_size: int = 100,
    create_if_missing: bool = True,
):
    """Upsert vectors into Pinecone (creates index if needed)."""
    api_key = api_key or os.getenv("PINECONE_API_KEY")
    environment = environment or os.getenv("PINECONE_ENV", "us-east-1")
    if not api_key:
        raise ValueError("PINECONE_API_KEY required.")

    pc = Pinecone(api_key=api_key)
    dim = len(vectors[0])

    if index_name not in pc.list_indexes().names():
        if not create_if_missing:
            raise RuntimeError(f"Index '{index_name}' does not exist.")
        logger.info("Creating Pinecone index '%s' (dim=%d)", index_name, dim)
        pc.create_index(
            name=index_name,
            dimension=dim,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region=environment),
        )

    index = pc.Index(index_name)
    metadatas = metadatas or [{}] * len(ids)

    total = 0
    for i in range(0, len(ids), batch_size):
        batch = list(zip(
            ids[i:i + batch_size],
            vectors[i:i + batch_size],
            metadatas[i:i + batch_size],
        ))
        index.upsert(vectors=batch)
        total += len(batch)
        logger.info("Upserted batch %d–%d", i, i + len(batch))

    logger.info("Total upserted: %d vectors", total)


# ── Full Pipeline ─────────────────────────────────────────────────────────────

def process_and_upsert(
    source: str,
    index_name: str,
    chunk_size: int = 512,
    chunk_overlap: int = 128,
    pinecone_api_key: Optional[str] = None,
    pinecone_env: Optional[str] = None,
) -> int:
    """Load → Chunk → Embed → Upsert.  Returns number of vectors upserted."""
    docs = load_documents(source)
    logger.info("Loaded %d documents from %s", len(docs), source)

    chunks = chunk_documents(docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    logger.info("Created %d chunks", len(chunks))
    if not chunks:
        return 0

    texts = [c["text"] for c in chunks]
    vectors = embed_texts(texts)

    ids = [c.get("id") or str(uuid4()) for c in chunks]
    metadatas = [{**c.get("metadata", {}), "text": c["text"]} for c in chunks]

    upsert_vectors(
        index_name, ids, vectors, metadatas,
        api_key=pinecone_api_key, environment=pinecone_env,
    )
    return len(ids)


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    from dotenv import load_dotenv

    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")

    ap = argparse.ArgumentParser(description="Ingest documents into Pinecone")
    ap.add_argument("source", help="File or directory to ingest")
    ap.add_argument("--index", required=True, help="Pinecone index name")
    ap.add_argument("--chunk-size", type=int, default=512)
    ap.add_argument("--chunk-overlap", type=int, default=128)
    args = ap.parse_args()

    count = process_and_upsert(
        args.source, args.index,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
    )
    print(f"\nDone — upserted {count} vectors into '{args.index}'")
