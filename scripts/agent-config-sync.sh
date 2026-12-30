#!/bin/bash
# Keeps the agent config of a remote T3 Code machine equal to this repo.
#   agent-config-sync.sh            pull main, then link the config
#   agent-config-sync.sh install    the same, and repeat it every 15 minutes
# It needs no admin rights, Homebrew or stow. The main Mac uses bootstrap.sh.
set -euo pipefail

readonly LABEL="com.berenar.agent-config-sync"
readonly INTERVAL_SECONDS=900
readonly MAIN_MAC_HOME="/Users/berenar"

repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
packages="$repo_dir/dotfiles"
claude_src="$packages/claude/.claude"
claude_dir="$HOME/.claude"

log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"; }

# ------------------------------------------------------------------------------
# Files
# ------------------------------------------------------------------------------

keep_original() {
	local target="$1"
	[[ -e "$target" && ! -L "$target" ]] || return 0
	if [[ -e "$target.before-sync" ]]; then
		log "Refusing to replace $target: $target.before-sync already exists" >&2
		return 1
	fi
	mv "$target" "$target.before-sync"
	log "Moved $target to $target.before-sync"
}

link() {
	local source="$1" target="$2"
	[[ "$(readlink "$target" || true)" != "$source" ]] || return 0
	keep_original "$target"
	mkdir -p "$(dirname "$target")"
	ln -sfn "$source" "$target"
	log "Linked $target"
}

link_skills() {
	local skill target
	# Claude Code writes its own skills/synced folder, so only single skills are links.
	mkdir -p "$claude_dir/skills"
	for skill in "$packages"/agents/.agents/skills/*/SKILL.md; do
		skill="$(dirname "$skill")"
		link "$skill" "$claude_dir/skills/$(basename "$skill")"
	done
	for target in "$claude_dir"/skills/*; do
		[[ -L "$target" && ! -e "$target" ]] || continue
		[[ "$(readlink "$target")" == "$packages"/* ]] || continue
		rm "$target"
		log "Removed $target"
	done
}

write_settings() {
	local target="$claude_dir/settings.json" marker="$claude_dir/.settings-synced" temporary
	temporary="$(mktemp "$target.XXXXXX")"
	sed "s#$MAIN_MAC_HOME/#$HOME/#g" "$claude_src/settings.json" >"$temporary"
	if cmp -s "$temporary" "$target"; then
		rm "$temporary"
		touch "$marker"
		return 0
	fi
	if [[ ! -e "$marker" ]] && ! keep_original "$target"; then
		rm "$temporary"
		return 1
	fi
	mv "$temporary" "$target"
	touch "$marker"
	log "Wrote $target"
}

apply_config() {
	local item
	link "$packages/agents/.agents" "$HOME/.agents"
	for item in CLAUDE.md agents commands hooks keybindings.json; do
		link "$claude_src/$item" "$claude_dir/$item"
	done
	link_skills
	write_settings
	if [[ -d "$HOME/.codex" ]]; then
		link "$packages/codex/.codex/AGENTS.md" "$HOME/.codex/AGENTS.md"
	fi
}

# ------------------------------------------------------------------------------
# Updates
# ------------------------------------------------------------------------------

pull_main() {
	# The repo is public, so skip credential helpers that could open a prompt.
	GIT_TERMINAL_PROMPT=0 git -C "$repo_dir" -c credential.helper= \
		-c http.lowSpeedLimit=1000 -c http.lowSpeedTime=30 pull --quiet --ff-only origin main
}

install_job() {
	local plist="$HOME/Library/LaunchAgents/$LABEL.plist" log_file="$HOME/Library/Logs/agent-config-sync.log" domain
	mkdir -p "$(dirname "$plist")" "$(dirname "$log_file")"
	cat >"$plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>Label</key>
	<string>$LABEL</string>
	<key>ProgramArguments</key>
	<array>
		<string>/bin/bash</string>
		<string>$repo_dir/scripts/agent-config-sync.sh</string>
	</array>
	<key>RunAtLoad</key>
	<true/>
	<key>StartInterval</key>
	<integer>$INTERVAL_SECONDS</integer>
	<key>LimitLoadToSessionType</key>
	<array>
		<string>Aqua</string>
		<string>Background</string>
	</array>
	<key>StandardOutPath</key>
	<string>$log_file</string>
	<key>StandardErrorPath</key>
	<string>$log_file</string>
</dict>
</plist>
PLIST
	# A user who only logs in over SSH has no gui domain.
	for domain in "gui/$UID" "user/$UID"; do
		launchctl bootout "$domain/$LABEL" 2>/dev/null || true
		if launchctl bootstrap "$domain" "$plist"; then
			log "Installed $LABEL in $domain, log: $log_file"
			return 0
		fi
	done
	log "launchd refused $plist" >&2
	return 1
}

# ------------------------------------------------------------------------------
# Main
# ------------------------------------------------------------------------------

if [[ -L "$claude_dir" || -L "$claude_dir/settings.json" ]]; then
	log "This machine uses stow (bootstrap.sh), nothing to do here" >&2
	exit 1
fi

status=0
pull_main || {
	status=1
	log "Pull failed, using the config that is already here" >&2
}
apply_config
if [[ "${1:-}" == "install" ]]; then
	install_job
fi
exit "$status"
