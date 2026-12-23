#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

log() { printf '\n\033[1;34m==>\033[0m %s\n' "$*"; }

export PATH="$PATH:/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin"
if ! command -v brew >/dev/null 2>&1; then
  log "Installing Homebrew"
  installer=$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)
  /bin/bash -c "$installer"
fi

log "brew bundle"
brew bundle --file "$REPO_DIR/Brewfile"

if ! command -v stow >/dev/null 2>&1; then
  echo "stow not found after brew bundle; aborting" >&2
  exit 1
fi

log "Generating Codex AGENTS.md from shared instructions"
bash "$REPO_DIR/scripts/build-codex-agents-md.sh"

log "Stowing all packages"
cd "$REPO_DIR/dotfiles"
mkdir -p "$HOME/.local/bin" "$HOME/.local/libexec" "$HOME/.config" "$HOME/.claude" "$HOME/.codex" "$HOME/.t3/userdata" "$HOME/Library/LaunchAgents"
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
packages=(*/)
stow -t "$HOME" "${packages[@]%/}"
cd "$REPO_DIR"

log "Fixing SSH config permissions"
chmod 600 "$HOME/.ssh/config"

if ! [ -x "$HOME/.local/bin/claude" ]; then
  log "Installing Claude Code CLI"
  installer=$(curl -fsSL https://claude.ai/install.sh)
  bash -c "$installer"
fi

log "Setting up Claude config dir (claude-mvst)"
CLAUDE_SRC="$REPO_DIR/dotfiles/claude/.claude"
config_dir="$HOME/.claude-mvst"
mkdir -p "$config_dir"
items=(agents CLAUDE.md commands hooks instructions keybindings.json output-styles settings.json skills)
for item in "${items[@]}"; do
  target="$config_dir/$item"
  if [[ -e "$target" && ! -L "$target" ]]; then
    echo "Refusing to overwrite $target" >&2
    exit 1
  fi
done
for item in "${items[@]}"; do
  ln -sfn "$CLAUDE_SRC/$item" "$config_dir/$item"
done

log "Registering Claude Code MCP servers"
bash "$REPO_DIR/scripts/claude-mcp-servers.sh"

log "Applying macOS defaults"
bash "$REPO_DIR/scripts/macos-config.sh"

log "Done. Open a new shell and start tmux; press prefix + I inside tmux to install plugins if TPM hasn't already."
