"""Smart chunking: semantic-aware splitting with metadata enrichment."""

import logging
from pathlib import Path
from typing import List, Dict

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document

logger = logging.getLogger(__name__)


def chunk_documents(
    docs: List[Dict],
    chunk_size: int = 512,
    chunk_overlap: int = 128,
    min_chunk_length: int = 50,
) -> List[Dict]:
    """Split documents into overlapping chunks.

    Args:
        docs: List of {'text': str, 'metadata': dict}.
        chunk_size: Maximum characters per chunk.
        chunk_overlap: Overlap between consecutive chunks.
        min_chunk_length: Skip chunks shorter than this.

    Returns:
        List of {'id': str, 'text': str, 'metadata': dict} chunks.
    """
    if not docs:
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", ", ", " ", ""],
        length_function=len,
    )

    lc_docs = [
        Document(page_content=d["text"], metadata=d.get("metadata", {}))
        for d in docs
    ]
    split_docs = splitter.split_documents(lc_docs)

    chunks: List[Dict] = []
    for sd in split_docs:
        text = sd.page_content.strip()
        if len(text) < min_chunk_length:
            continue

        meta = dict(sd.metadata or {})
        source = meta.get("filename", "unknown")
        chunk_idx = len(chunks)
        meta["chunk_index"] = chunk_idx
        meta["chunk_size"] = len(text)

        chunks.append({
            "id": f"{source}::chunk-{chunk_idx}",
            "text": text,
            "metadata": meta,
        })

    logger.info(
        "Created %d chunks from %d docs (filtered < %d chars)",
        len(chunks), len(docs), min_chunk_length,
    )
    return chunks


if __name__ == "__main__":
    import argparse

    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser()
    ap.add_argument("source", help="Text file to chunk (for testing)")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--overlap", type=int, default=128)
    args = ap.parse_args()

    text = Path(args.source).read_text(encoding="utf-8")
    result = chunk_documents(
        [{"text": text, "metadata": {"source": args.source}}],
        args.size,
        args.overlap,
    )
    print(f"Produced {len(result)} chunks")
