#!/bin/bash

main_session_transcript() {
	[ ! -t 0 ] || return 1
	jq -er 'select((.agent_id // "") == "") | (.transcript_path // "") | select(contains("/subagents/") | not)'
}

has_pending_background_agents() {
	local transcript="$1" count
	[ -f "$transcript" ] || return 1
	count=$(grep '"subtype":"turn_duration"' "$transcript" 2>/dev/null | tail -1 \
		| grep -oE '"pendingBackgroundAgentCount":[0-9]+' | grep -oE '[0-9]+$' || true)
	[ -n "$count" ] && [ "$count" -ge 1 ]
}

# Returns 0 only inside tmux with a pane to target.
# Callers use `require_live_tmux_pane || exit 0`.
require_live_tmux_pane() {
	[ -n "${TMUX:-}" ] || return 1
	[ -n "${TMUX_PANE:-}" ] || return 1
}

# Returns 0 when the terminal emulator (kitty) is the frontmost macOS app.
# Switching terminals means changing only this check.
is_kitty_frontmost() {
	local front
	front=$(lsappinfo info -only name "$(lsappinfo front)" 2>/dev/null || true)
	[[ "$front" == *'"kitty"'* ]]
}

# Sets or clears a per-window tmux flag tracking "Claude is actively working in
# this window". Returns non-zero (so callers can `|| exit 0`) when the event is
# not a real main-session activity event for a live tmux pane: outside tmux, or
# a subagent on "on".
#   set_window_activity_flag @claude_running on
#   set_window_activity_flag @claude_running off
set_window_activity_flag() {
	local option="$1" action="${2:-off}"

	require_live_tmux_pane || return 1

	if [ "$action" = "on" ]; then
		main_session_transcript >/dev/null || return 1
		tmux set-option -w -t "$TMUX_PANE" "$option" 1 2>/dev/null || true
	else
		tmux set-option -uw -t "$TMUX_PANE" "$option" 2>/dev/null || true
	fi
}
