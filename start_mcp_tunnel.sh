#!/usr/bin/env bash
# Spustí MCP server + Cloudflare Tunnel a vypíše veřejnou URL
set -e

export ANDROID_HOME=/opt/android-sdk
export FLUTTER_ROOT=/opt/flutter
export PATH=/opt/flutter/bin:/opt/android-sdk/platform-tools:/opt/android-sdk/cmdline-tools/latest/bin:$PATH

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_MCP=/tmp/mcp_server.log
LOG_CF=/tmp/cloudflared.log

echo "==> Spouštím MCP server na portu 8765..."
python3 "$SCRIPT_DIR/flutter_android_mcp_server.py" > "$LOG_MCP" 2>&1 &
MCP_PID=$!
echo "    PID: $MCP_PID  log: $LOG_MCP"

# Počkej než server nastartuje
sleep 3

echo "==> Spouštím Cloudflare Tunnel..."
cloudflared tunnel --url http://localhost:8765 > "$LOG_CF" 2>&1 &
CF_PID=$!
echo "    PID: $CF_PID  log: $LOG_CF"

# Počkej na URL (max 30s)
echo "==> Čekám na veřejnou URL..."
for i in $(seq 1 30); do
    URL=$(grep -o 'https://[a-zA-Z0-9.-]*\.trycloudflare\.com' "$LOG_CF" 2>/dev/null | head -1)
    if [ -n "$URL" ]; then
        echo ""
        echo "╔══════════════════════════════════════════════════════════════╗"
        echo "║  MCP Server je dostupný na:                                 ║"
        echo "║  $URL/mcp"
        echo "╚══════════════════════════════════════════════════════════════╝"
        echo ""
        echo "Přidej do Claude Desktop / claude_desktop_config.json:"
        echo '{'
        echo '  "mcpServers": {'
        echo '    "flutter-android": {'
        echo '      "type": "http",'
        echo "      \"url\": \"$URL/mcp\""
        echo '    }'
        echo '  }'
        echo '}'
        break
    fi
    sleep 1
done

echo ""
echo "Pro zastavení: kill $MCP_PID $CF_PID"
echo "Logy:  tail -f $LOG_MCP $LOG_CF"

# Drž proces nahoře
wait $MCP_PID
