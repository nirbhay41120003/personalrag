"""Centralized configuration for the RAG backend."""

import os
from dotenv import load_dotenv

load_dotenv()

# ── API Keys ──────────────────────────────────────────────────────────────────
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "personal-rag")
PINECONE_ENV = os.getenv("PINECONE_ENV", "us-east-1")

PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
PERPLEXITY_MODEL = os.getenv("PERPLEXITY_MODEL", "sonar")

# ── Embedding Model (must match what was used during ingestion) ───────────────
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSION = 384

# ── Retrieval Settings ────────────────────────────────────────────────────────
DEFAULT_TOP_K = 5
SCORE_THRESHOLD = 0.35          # discard chunks below this cosine similarity
RERANK_ENABLED = True           # lightweight cross-encoder reranking
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
RERANK_TOP_N = 3                # keep top N after reranking

# ── Chunking defaults (used by ingest) ────────────────────────────────────────
CHUNK_SIZE = 512
CHUNK_OVERLAP = 128
MIN_CHUNK_LENGTH = 50           # skip chunks shorter than this

# ── Server ────────────────────────────────────────────────────────────────────
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", 8000))
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,https://*.vercel.app"
).split(",")

# ── LLM Settings ──────────────────────────────────────────────────────────────
LLM_TEMPERATURE = 0.7
LLM_MAX_TOKENS = 1024
MAX_CONVERSATION_TURNS = 10     # how many past turns to keep in memory
