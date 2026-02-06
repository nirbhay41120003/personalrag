#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# start_tunnel.sh — Start the named Cloudflare Tunnel + Backend together
#
# Run setup_tunnel.sh once first, then use this daily.
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

PORT="${PORT:-8000}"
HOST="${HOST:-0.0.0.0}"
WORKERS="${WORKERS:-2}"
TUNNEL_NAME="${TUNNEL_NAME:-personalrag}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Activate venv
if [[ -f "$SCRIPT_DIR/.venv/bin/activate" ]]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

echo "🚀  Starting backend on $HOST:$PORT"
gunicorn backend.main:app \
    --bind "$HOST:$PORT" \
    --workers "$WORKERS" \
    --worker-class uvicorn.workers.UvicornWorker \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - &
BACKEND_PID=$!

echo "🌐  Starting Cloudflare tunnel: $TUNNEL_NAME"
cloudflared tunnel run "$TUNNEL_NAME" &
TUNNEL_PID=$!

cleanup() {
    echo -e "\n🛑  Shutting down..."
    kill $BACKEND_PID 2>/dev/null || true
    kill $TUNNEL_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "✅  Backend PID: $BACKEND_PID | Tunnel PID: $TUNNEL_PID"
echo "   Press Ctrl+C to stop both."
wait
