#!/usr/bin/env bash
set -euo pipefail

CLAUDE_BIN="$HOME/.local/bin/claude"
CLAUDE_CONFIG_DIRS=("$HOME/.claude-mvst")
GCLOUD_DIR="$HOME/.config/gcloud"
ANALYTICS_MCP_VERSION="1.1.1"

register_user_mcp_server() {
  local name="$1"
  shift
  "$CLAUDE_BIN" mcp remove --scope user "$name" >/dev/null 2>&1 || true
  "$CLAUDE_BIN" mcp add "$name" --scope user "$@"
}

for config_dir in "${CLAUDE_CONFIG_DIRS[@]}"; do
  export CLAUDE_CONFIG_DIR="$config_dir"

  register_user_mcp_server analytics-mcp \
    -e GOOGLE_APPLICATION_CREDENTIALS="$GCLOUD_DIR/analytics-mcp-credentials.json" \
    -e GOOGLE_CLOUD_PROJECT=bernat-analytics-mcp \
    -- "$(brew --prefix)/bin/pipx" run --spec "analytics-mcp==$ANALYTICS_MCP_VERSION" analytics-mcp
done
