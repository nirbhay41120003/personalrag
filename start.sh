#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# start.sh — Launch the RAG backend on Mac Mini behind Cloudflare Tunnel
#
# Usage:
#   chmod +x start.sh
#   ./start.sh                  # starts uvicorn on port 8000
#   ./start.sh --with-tunnel    # also starts cloudflared tunnel
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

PORT="${PORT:-8000}"
HOST="${HOST:-0.0.0.0}"
WORKERS="${WORKERS:-2}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Activate venv if present
if [[ -f "$SCRIPT_DIR/.venv/bin/activate" ]]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

echo "🚀  Starting Personal RAG backend on $HOST:$PORT (workers=$WORKERS)"

# Start gunicorn with uvicorn workers (production-grade)
gunicorn backend.main:app \
    --bind "$HOST:$PORT" \
    --workers "$WORKERS" \
    --worker-class uvicorn.workers.UvicornWorker \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - &

GUNICORN_PID=$!
echo "✅  Gunicorn PID: $GUNICORN_PID"

# Optionally start Cloudflare tunnel (named tunnel with multi-service routing)
if [[ "${1:-}" == "--with-tunnel" ]]; then
    if ! command -v cloudflared &>/dev/null; then
        echo "❌  cloudflared not found. Install it first:"
        echo "    brew install cloudflared"
        kill $GUNICORN_PID
        exit 1
    fi
    echo "🌐  Starting named Cloudflare tunnel 'health-api' → rag.nirbhay.engineer"
    cloudflared tunnel run health-api &
    TUNNEL_PID=$!
    echo "✅  Tunnel PID: $TUNNEL_PID"
fi

# Trap Ctrl-C to clean up
cleanup() {
    echo -e "\n🛑  Shutting down..."
    kill $GUNICORN_PID 2>/dev/null || true
    [[ -v TUNNEL_PID ]] && kill $TUNNEL_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM

wait
