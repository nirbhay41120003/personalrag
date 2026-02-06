# Personal RAG System

A production-ready Retrieval-Augmented Generation (RAG) system that enables intelligent, context-aware conversations using your personal knowledge base. Built with **Perplexity Sonar**, **Pinecone**, and **cross-encoder reranking** for optimal retrieval accuracy.

## 🚀 Live Demo

Experience the live system at: **[chat.nirbhay.engineer](https://chat.nirbhay.engineer)**

## ✨ Features

- **Intelligent Document Retrieval**: Semantic search across personal documents using advanced embeddings
- **Accurate Reranking**: Cross-encoder reranking to filter noise and surface the most relevant context
- **Conversational AI**: Context-aware responses powered by Perplexity Sonar LLM
- **Session Management**: Maintains conversation history for coherent multi-turn dialogues
- **Production Deployment**: Backend hosted on Mac Mini, exposed securely via Cloudflare Tunnel
- **Modern Frontend**: Responsive React UI deployed on Vercel

## Architecture

```
docs/  →  ingest/  →  Pinecone (vector DB)
                          ↓
frontend (Vercel)  →  backend (Mac Mini + Cloudflare Tunnel)  →  Perplexity Sonar
```

**Technology Stack:**

- **Frontend**: React + Vite, deployed on Vercel
- **Backend**: FastAPI on Mac Mini, exposed via Cloudflare Tunnel
- **Embeddings**: `all-MiniLM-L6-v2` (local, consistent across ingestion and querying)
- **Reranking**: `cross-encoder/ms-marco-MiniLM-L-6-v2` (precision filtering)
- **LLM**: Perplexity Sonar API

## 🚦 Quick Start

### 1. Install Dependencies

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Fill in PINECONE_API_KEY, PERPLEXITY_API_KEY
```

### 3. Ingest Documents

```bash
python -m ingest.embed_and_upsert docs --index personal-rag
```

### 4. Run Backend Locally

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

### 6. Configure Frontend

Set `VITE_API_URL` in Vercel environment variables to your tunnel URL.

## 📁 Project Structure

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

## 🔌 API Endpoints

- `POST /chat` - Send a message and receive RAG-enhanced response
- `POST /retrieve` - Retrieve relevant documents without LLM generation
- `POST /clear-history` - Clear conversation history for a session
- `GET /health` - Health check endpoint

## 🛠️ Development

### Local Development

```bash
# Start backend with hot reload
uvicorn backend.main:app --reload

# Start frontend dev server
cd frontend && npm run dev
```

### Environment Variables

**Backend (.env):**
- `PINECONE_API_KEY` - Your Pinecone API key
- `PERPLEXITY_API_KEY` - Your Perplexity API key
- `PINECONE_INDEX` - Pinecone index name (default: personal-rag)

**Frontend (Vercel):**
- `VITE_API_URL` - Backend API URL (Cloudflare Tunnel URL)

## 📝 License

This project is open source and available under the MIT License.

## 👤 Author

**Nirbhay**
- Website: [chat.nirbhay.engineer](https://chat.nirbhay.engineer)
- GitHub: [@nirbhay41120003](https://github.com/nirbhay41120003)

---

Built with ❤️ using FastAPI, React, Pinecone, and Perplexity Sonar

