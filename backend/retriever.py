"""Retriever: semantic search + optional cross-encoder reranking.

CRITICAL FIX: Uses the SAME local SentenceTransformer model that was used
during ingestion, instead of the HF Inference API (which produced different
embeddings and caused poor retrieval quality).
"""

import os
import logging
from typing import List, Dict, Optional

from sentence_transformers import SentenceTransformer, CrossEncoder
from pinecone import Pinecone

from backend.config import (
    PINECONE_API_KEY,
    EMBEDDING_MODEL_NAME,
    SCORE_THRESHOLD,
    RERANK_ENABLED,
    RERANK_MODEL,
    RERANK_TOP_N,
)

logger = logging.getLogger(__name__)


class PineconeRetriever:
    """Retrieve + rerank documents from Pinecone."""

    def __init__(
        self,
        index_name: str,
        api_key: Optional[str] = None,
    ):
        self.index_name = index_name
        api_key = api_key or PINECONE_API_KEY
        if not api_key:
            raise ValueError("PINECONE_API_KEY required.")

        # Pinecone client
        self.pc = Pinecone(api_key=api_key)
        self.index = self.pc.Index(index_name)

        # Same embedding model used at ingest time
        logger.info("Loading embedding model: %s", EMBEDDING_MODEL_NAME)
        self.embed_model = SentenceTransformer(EMBEDDING_MODEL_NAME, device="cpu")

        # Cross-encoder for reranking (lightweight, ~22 MB)
        self.reranker: Optional[CrossEncoder] = None
        if RERANK_ENABLED:
            logger.info("Loading rerank model: %s", RERANK_MODEL)
            self.reranker = CrossEncoder(RERANK_MODEL, device="cpu")

    # ── Embed ─────────────────────────────────────────────────────────────────

    def _embed_query(self, query: str) -> List[float]:
        """Embed query with the SAME model used during ingestion."""
        vec = self.embed_model.encode(
            query,
            convert_to_tensor=False,
            normalize_embeddings=True,
        )
        return vec.tolist()

    # ── Retrieve ──────────────────────────────────────────────────────────────

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        score_threshold: Optional[float] = None,
    ) -> List[Dict]:
        """Retrieve top-k docs, filter by score, optionally rerank.

        Args:
            query: User question.
            top_k: Candidates to fetch from Pinecone (before reranking).
            score_threshold: Minimum cosine similarity (default from config).

        Returns:
            List of {'id', 'score', 'text', 'metadata'} dicts.
        """
        threshold = score_threshold if score_threshold is not None else SCORE_THRESHOLD
        # Fetch more candidates when reranking so the reranker has options
        fetch_k = top_k * 2 if self.reranker else top_k

        query_vec = self._embed_query(query)

        results = self.index.query(
            vector=query_vec,
            top_k=fetch_k,
            include_metadata=True,
        )

        docs: List[Dict] = []
        for match in results.get("matches", []):
            score = match.get("score", 0)
            if score < threshold:
                continue
            docs.append({
                "id": match.get("id"),
                "score": round(score, 4),
                "text": match.get("metadata", {}).get("text", ""),
                "metadata": match.get("metadata", {}),
            })

        if not docs:
            logger.info("No docs above threshold %.2f for query: %s", threshold, query[:80])
            return []

        # ── Rerank ────────────────────────────────────────────────────────────
        if self.reranker and len(docs) > 1:
            pairs = [(query, d["text"]) for d in docs]
            rerank_scores = self.reranker.predict(pairs)
            for doc, rs in zip(docs, rerank_scores):
                doc["rerank_score"] = round(float(rs), 4)
            docs.sort(key=lambda d: d["rerank_score"], reverse=True)
            docs = docs[:RERANK_TOP_N]
            logger.info("Reranked %d → %d docs", len(pairs), len(docs))

        return docs
