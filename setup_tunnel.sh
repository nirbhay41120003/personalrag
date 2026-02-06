#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# setup_tunnel.sh — One-time Cloudflare Tunnel setup for Mac Mini
#
# This creates a NAMED tunnel with a stable URL (not the random trycloudflare
# URL that changes on each restart). Run this ONCE, then use start.sh daily.
#
# Prerequisites:
#   brew install cloudflared
#   cloudflared login          # authenticate with your Cloudflare account
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail

TUNNEL_NAME="${TUNNEL_NAME:-personalrag}"
HOSTNAME="${TUNNEL_HOSTNAME:-}"        # e.g. api.yourdomain.com
PORT="${PORT:-8000}"

echo "═══════════════════════════════════════════════════════════════"
echo "  Cloudflare Tunnel Setup for Personal RAG Backend"
echo "═══════════════════════════════════════════════════════════════"

# Step 1: Check cloudflared
if ! command -v cloudflared &>/dev/null; then
    echo "Installing cloudflared..."
    brew install cloudflared
fi

# Step 2: Check login
if [[ ! -f "$HOME/.cloudflared/cert.pem" ]]; then
    echo ""
    echo "📋  You need to authenticate with Cloudflare first."
    echo "    This will open a browser — select your domain."
    echo ""
    cloudflared login
fi

# Step 3: Create named tunnel
echo ""
echo "Creating tunnel: $TUNNEL_NAME"
cloudflared tunnel create "$TUNNEL_NAME" 2>/dev/null || echo "(tunnel already exists)"

# Step 4: Get tunnel ID
TUNNEL_ID=$(cloudflared tunnel list | grep "$TUNNEL_NAME" | awk '{print $1}')
echo "Tunnel ID: $TUNNEL_ID"

# Step 5: Write config
CONFIG_DIR="$HOME/.cloudflared"
CONFIG_FILE="$CONFIG_DIR/config.yml"

cat > "$CONFIG_FILE" <<EOF
tunnel: $TUNNEL_ID
credentials-file: $CONFIG_DIR/${TUNNEL_ID}.json

ingress:
  - hostname: ${HOSTNAME:-"*"}
    service: http://localhost:$PORT
  - service: http_status:404
EOF

echo ""
echo "✅  Config written to $CONFIG_FILE"
cat "$CONFIG_FILE"

# Step 6: DNS route (if hostname provided)
if [[ -n "$HOSTNAME" ]]; then
    echo ""
    echo "Creating DNS route: $HOSTNAME → tunnel"
    cloudflared tunnel route dns "$TUNNEL_NAME" "$HOSTNAME" 2>/dev/null || echo "(DNS route already exists)"
    echo ""
    echo "═══════════════════════════════════════════════════════════════"
    echo "  🎉  Setup complete!"
    echo ""
    echo "  Your backend will be available at:"
    echo "    https://$HOSTNAME"
    echo ""
    echo "  Start the tunnel with:"
    echo "    cloudflared tunnel run $TUNNEL_NAME"
    echo ""
    echo "  Or use the start script:"
    echo "    ./start_tunnel.sh"
    echo "═══════════════════════════════════════════════════════════════"
else
    echo ""
    echo "═══════════════════════════════════════════════════════════════"
    echo "  ⚠️   No TUNNEL_HOSTNAME set. Using Quick Tunnel mode."
    echo ""
    echo "  For a stable URL, re-run with:"
    echo "    TUNNEL_HOSTNAME=api.yourdomain.com ./setup_tunnel.sh"
    echo ""
    echo "  For now, start with quick tunnel (random URL):"
    echo "    ./start.sh --with-tunnel"
    echo "═══════════════════════════════════════════════════════════════"
fi
