"""FastAPI backend for Personal RAG — Perplexity Sonar + Pinecone + Reranking."""

import logging
from contextlib import asynccontextmanager
from typing import Optional, List, Dict
from collections import defaultdict

import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from backend.config import (
    PERPLEXITY_API_KEY,
    PERPLEXITY_API_URL,
    PERPLEXITY_MODEL,
    PINECONE_INDEX,
    LLM_TEMPERATURE,
    LLM_MAX_TOKENS,
    MAX_CONVERSATION_TURNS,
    ALLOWED_ORIGINS,
    HOST,
    PORT,
)
from backend.retriever import PineconeRetriever
from backend.prompts import build_rag_prompt, build_simple_prompt

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

# ── Globals ───────────────────────────────────────────────────────────────────

_retriever: Optional[PineconeRetriever] = None

# Simple in-memory conversation store  {session_id: [messages]}
_conversations: Dict[str, List[Dict]] = defaultdict(list)


def get_retriever() -> PineconeRetriever:
    global _retriever
    if _retriever is None:
        _retriever = PineconeRetriever(index_name=PINECONE_INDEX)
        logger.info("Initialized retriever on index: %s", PINECONE_INDEX)
    return _retriever


# ── Lifespan: preload models at startup ───────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Pre-load embedding + reranker models so the first request is fast."""
    logger.info("Preloading models...")
    get_retriever()
    logger.info("Models ready. Server accepting requests.")
    yield
    logger.info("Shutting down.")


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(title="Personal RAG", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── LLM Call ──────────────────────────────────────────────────────────────────

def call_perplexity(system_prompt: str, user_message: str) -> str:
    if not PERPLEXITY_API_KEY:
        raise ValueError("PERPLEXITY_API_KEY is not set.")

    payload = {
        "model": PERPLEXITY_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        "temperature": LLM_TEMPERATURE,
        "max_tokens": LLM_MAX_TOKENS,
    }
    headers = {
        "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
        "Content-Type": "application/json",
    }

    try:
        resp = requests.post(
            PERPLEXITY_API_URL, json=payload, headers=headers, timeout=60
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]
    except requests.RequestException as e:
        logger.error("Perplexity API error: %s", e)
        raise HTTPException(status_code=502, detail=f"LLM API error: {e}")


# ── Models ────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    query: str
    use_rag: bool = True
    top_k: int = 5
    session_id: str = "default"     # conversation memory key


class ChatResponse(BaseModel):
    query: str
    response: str
    context_used: Optional[list] = None
    model: str = PERPLEXITY_MODEL


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "model": PERPLEXITY_MODEL, "version": "2.0.0"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Main chat endpoint with RAG retrieval, reranking, and conversation memory."""
    try:
        history = _conversations[req.session_id]
        context_used: list = []

        if req.use_rag:
            retriever = get_retriever()
            docs = retriever.retrieve(req.query, top_k=req.top_k)
            context_used = docs
            system, user_msg = build_rag_prompt(req.query, docs, history)
        else:
            system, user_msg = build_simple_prompt(req.query, history)

        answer = call_perplexity(system, user_msg)

        # Update conversation memory
        history.append({"role": "user", "content": req.query})
        history.append({"role": "assistant", "content": answer})

        # Trim to max turns
        max_msgs = MAX_CONVERSATION_TURNS * 2
        if len(history) > max_msgs:
            _conversations[req.session_id] = history[-max_msgs:]

        return ChatResponse(
            query=req.query,
            response=answer,
            context_used=context_used,
            model=PERPLEXITY_MODEL,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error in /chat: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/retrieve")
async def retrieve(req: ChatRequest):
    """Return raw retrieved + reranked chunks (no LLM call)."""
    try:
        retriever = get_retriever()
        docs = retriever.retrieve(req.query, top_k=req.top_k)
        return {"query": req.query, "documents": docs, "count": len(docs)}
    except Exception as e:
        logger.exception("Error in /retrieve: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/clear-history")
async def clear_history(session_id: str = "default"):
    """Clear conversation memory for a session."""
    _conversations.pop(session_id, None)
    return {"status": "cleared", "session_id": session_id}


# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT)
