# Personal RAG

A personal Retrieval-Augmented Generation chatbot powered by **Perplexity Sonar**, **Pinecone**, and **cross-encoder reranking**.

## Architecture

```
docs/  →  ingest/  →  Pinecone (vector DB)
                          ↓
frontend (Vercel)  →  backend (Mac Mini + Cloudflare Tunnel)  →  Perplexity Sonar
```

- **Frontend**: React + Vite, deployed on Vercel
- **Backend**: FastAPI on Mac Mini, exposed via Cloudflare Tunnel
- **Embeddings**: `all-MiniLM-L6-v2` (local, same model for ingest + query)
- **Reranking**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (filters noise)
- **LLM**: Perplexity Sonar API

## Quick Start

### 1. Install dependencies

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Fill in PINECONE_API_KEY, PERPLEXITY_API_KEY
```

### 3. Ingest documents

```bash
python -m ingest.embed_and_upsert docs --index personal-rag
```

### 4. Run backend locally

```bash
python -m backend.main
# API at http://localhost:8000
```

### 5. Expose via Cloudflare Tunnel

**Quick tunnel (random URL, good for testing):**
```bash
./start.sh --with-tunnel
```

**Named tunnel (stable URL, for production):**
```bash
# One-time setup:
brew install cloudflared
cloudflared login
TUNNEL_HOSTNAME=api.yourdomain.com ./setup_tunnel.sh

# Daily start:
./start_tunnel.sh
```

### 6. Point frontend to your tunnel

Set `VITE_API_URL` in Vercel environment variables to your tunnel URL.

## Project Structure

```
backend/
  config.py       – centralized settings
  main.py         – FastAPI app (chat, retrieve, clear-history)
  prompts.py      – prompt templates with conversation history
  retriever.py    – Pinecone search + cross-encoder reranking
ingest/
  parse_docs.py   – document loaders (txt, md, pdf, csv, json)
  chunker.py      – smart chunking with overlap
  embed_and_upsert.py – embed + upsert pipeline
frontend/
  ChatWidget.jsx  – React chat UI
  api.js          – API client with session management
docs/             – your personal documents
```
