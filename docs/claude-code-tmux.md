# Claude Code ↔ tmux monitoring

A small system that surfaces, at a glance, which Claude Code sessions are
**thinking** and which are **waiting for input**, across every tmux window — in
the tmux status bar and a tiled live monitor.

## How it works, in one picture

```
Claude Code hooks            tmux window options              consumers
(producers)                  (shared state)                   (readers)

UserPromptSubmit ─┐          @claude_running          ┌─► window-status colour (amber)
Stop / Notif.  ───┤  set/    (thinking)               ├─► session switcher badges
SessionStart ─────┘  clear   @claude_waiting_unfocused ├─► tmux-claude-monitor tiles
                             window_bell_flag (native) └─► prefix+Enter jump (no display)
                             (waiting for input)
```

The **only shared state is a set of per-window tmux options.** Claude Code hooks
write them; several independent scripts read them. Nothing polls Claude directly
and there is no daemon — every consumer just reads tmux window flags on demand.

## The shared state (tmux window options)

| Flag | Meaning | Set by | Cleared by |
| --- | --- | --- | --- |
| `@claude_running` | Claude is actively responding ("thinking") | `set-claude-running.sh on` (UserPromptSubmit) | `set-claude-running.sh off` (Stop / Notification / SessionStart) |
| `window_bell_flag` | Waiting for input — window is **not** the current one | native tmux bell from `flag-tmux-window.sh` | tmux itself, automatically, when the window is viewed |
| `@claude_waiting_unfocused` | Waiting for input — window **is** current + attached, but kitty isn't frontmost | `flag-tmux-window.sh` | next `UserPromptSubmit`; **or** the moment the window comes into view — `tmux-clear-claude-alert` (wired to `session-window-changed` / `client-session-changed` / `client-attached`) for in-tmux navigation, plus the `pane-focus-in` hook for kitty regaining macOS focus |

Why two different "waiting" flags? tmux **refuses to raise the bell flag for a
client's own current window** (verified: even a raw `\a` written to the pane tty
is dropped). So when the just-finished session happens to be the window you're
looking at — but you've tabbed away from kitty to another macOS app — there is no
bell to raise. `flag-tmux-window.sh` detects that case and sets the
`@claude_waiting_unfocused` window option instead, which the consumers treat
exactly like a bell.

## Producers — the Claude Code hooks

Wired in `dotfiles/claude/.claude/settings.json`. All are `async` so they never
block the session — the one exception is the `Notification` →
`play-sound-if-unfocused.sh` hook, which is **not** marked `async` (it runs
synchronously and blocks on `afplay`).

| Hook event | Script | Effect |
| --- | --- | --- |
| `UserPromptSubmit` | `set-claude-running.sh on` | set `@claude_running`; clear `@claude_waiting_unfocused` (you're engaging with this window again) |
| `Stop` | `set-claude-running.sh off` + `flag-tmux-window.sh` | clear `@claude_running`; raise the waiting alert |
| `Notification` (`permission_prompt\|idle_prompt\|elicitation_dialog`) | `set-claude-running.sh off` + `flag-tmux-window.sh` (+ `play-sound-if-unfocused.sh`) | same as Stop, plus a sound if kitty isn't frontmost |
| `SessionStart` (`startup`) | `set-claude-running.sh off` | clear stale state |

No hook names the window. Claude Code generates a session title and sets it as
the terminal title, which tmux stores in `pane_title`. `automatic-rename-format`
in `.tmux.conf` uses that title as the window name for Claude panes.

### `flag-tmux-window.sh` — how the waiting alert is raised

1. Bail out unless this is a real **main-session** hook in a live tmux pane
   (skips subagents and
   sessions with pending background agents — see `helpers.sh`).
2. Read `window_active`, `session_attached`, `pane_tty` for the pane.
3. If the window **is** the current window of an **attached** session:
   - if kitty **is** frontmost → do nothing (you're already looking at it);
   - otherwise → set `@claude_waiting_unfocused 1`.
4. Otherwise → write a bell (`\a`) to the pane tty, which tmux turns into
   `window_bell_flag`.

`helpers.sh` provides the shared guards and utilities, each defined once and
reused across the hooks: `is_main_session_hook` (ignore subagents /
`/subagents/` transcripts), `has_pending_background_agents` (don't alert while
background agents are still running), `require_live_tmux_pane` (the shared "real
main-session activity in a live pane" guard — skips non-tmux contexts), `read_hook_input` (read the hook's stdin JSON),
`is_kitty_frontmost` (the single kitty-frontmost check), and `set_window_activity_flag`
(set/clear a window option, built on `require_live_tmux_pane`).

## Consumers — the readers

| Consumer | File | What it does |
| --- | --- | --- |
| **Live monitor** | `dotfiles/tmux/.local/bin/tmux-claude-monitor` | tiled tmux view mirroring every active Claude pane, colour-coded by state |
| **Alert jump shortcut** | `dotfiles/tmux/.local/bin/tmux-alert-indicator` | `prefix+Enter` jumps to the most-recently-alerted window |
| **Window-tab colour** | `dotfiles/tmux/.local/bin/tmux-claude-window-style` | amber window name while `@claude_running` is set |
| **Session switcher** | `dotfiles/tmux/.local/bin/tmux-session-switcher` | marks sessions that have a running Claude |

### Live monitor (`tmux-claude-monitor`)

`prefix + M` opens/attaches a `claude-monitor` tmux session; `prefix + G` jumps
from the focused tile to its real session. It hand-tiles one mirror pane per
active Claude window, with a coloured border: amber = thinking, red = waiting.
Idle Claude sessions are omitted. `--open-window` jumps to a session/window,
reusing the current kitty client when possible or spawning a new kitty window
otherwise. When it reuses an existing client it also runs `open -a kitty` to
bring the terminal to the foreground: `switch-client` alone redirects the tmux
client but leaves kitty backgrounded, so without it the jump would silently
switch to a window you can't see.

## Lifecycle of a "waiting for input" alert

Setting the alert is the easy half; the interesting part is the **clearing**,
which historically had a gap (see below).

```
Claude finishes (Stop / Notification)
        │
        ▼
flag-tmux-window.sh
        ├─ not current window ........... window_bell_flag = 1
        └─ current + attached + kitty bg  @claude_waiting_unfocused = 1

Cleared when:
  window_bell_flag           → tmux auto-clears the moment the window is viewed
  @claude_waiting_unfocused  → next UserPromptSubmit (set-claude-running.sh on)
                             → tmux-clear-claude-alert, on session-window-changed /
                               client-session-changed / client-attached (any in-tmux
                               navigation that brings the window on screen)
                             → pane-focus-in hook, on kitty regaining macOS focus
```

### The stuck-alert bug (fixed)

`@claude_waiting_unfocused` is a plain window option — unlike the native bell
flag, tmux does **not** auto-clear it on view. It stuck around and lingered
"since yesterday".

The fix took two rounds:

**Round 1 (incomplete)** added a `pane-focus-in` hook plus an explicit clear in
`open_window()`. The catch: **`pane-focus-in` only fires on real terminal focus
changes** (kitty gaining/losing macOS focus), **not** when you switch
windows/sessions *inside* tmux. So reaching a flagged window by switching to it —
the status pill (`--goto`), the session switcher, `prefix`+number, the monitor —
never fired the hook, and the flag stayed stuck. A flag on a window in a
*detached* session (`pane-focus-in` can't fire there at all) was doubly stuck.

**Round 2 (complete)** clears the option on the tmux hooks that actually fire when
a window comes into view through in-tmux navigation, via a small shared helper:

```tmux
set-hook -g pane-focus-in "set-option -uw -t '#{hook_pane}' @claude_waiting_unfocused"
set-hook -g session-window-changed "run-shell -b '$HOME/.local/bin/tmux-clear-claude-alert'"
set-hook -g client-session-changed "run-shell -b '$HOME/.local/bin/tmux-clear-claude-alert'"
set-hook -g client-attached "run-shell -b '$HOME/.local/bin/tmux-clear-claude-alert'"
```

`tmux-clear-claude-alert` clears `@claude_waiting_unfocused` on whatever window
each **focused** client currently has on screen. It only touches focused clients
so a background `switch-client` while you're in another app doesn't pre-clear a
window you haven't actually looked at — that clears once kitty returns to the
foreground (`pane-focus-in`). `open_window()` keeps its own explicit clear as a
belt-and-suspenders path.

Between them these cover every way a window reaches the screen: switch windows
(`session-window-changed`), switch sessions (`client-session-changed`), attach a
session (`client-attached`), and refocus kitty (`pane-focus-in`). All rely on
`set -g focus-events on`, already set.

## File map

```
dotfiles/claude/.claude/
  settings.json                     hook wiring (Stop / Notification / UserPromptSubmit / SessionStart)
  hooks/
    helpers.sh                      shared guards + utilities (main-session, background-agents, live-pane guard, kitty-frontmost, read-input, set flag)
    set-claude-running.sh           @claude_running on/off; clears @claude_waiting_unfocused on "on"
    flag-tmux-window.sh             raises the waiting alert (bell or @claude_waiting_unfocused)
    play-sound-if-unfocused.sh      plays a sound on Notification when kitty isn't frontmost (sync, not async)

dotfiles/tmux/
  .tmux.conf                        focus-events, alert-clear hooks, keybinds (M/G), status bar
  .local/bin/
    tmux-claude-monitor             tiled live monitor + --open-window / --jump
    tmux-alert-indicator            --goto (prefix+Enter), no display
    tmux-clear-claude-alert         clears @claude_waiting_unfocused on the focused client's on-screen window (hooks)
    tmux-claude-window-style        amber window name while @claude_running
    tmux-session-switcher           session picker, flags running Claude sessions
```

## Gotchas

- **kitty is assumed as the terminal** in two spots. `helpers.sh`
  `is_kitty_frontmost` does the frontmost detection (`lsappinfo front` /
  `lsappinfo info -only name`, matching `"kitty"`) for `flag-tmux-window.sh` and
  `play-sound-if-unfocused.sh`. `tmux-claude-monitor` spawns `kitty` windows and
  runs `open -a kitty` to raise it. Switching terminals means updating both.
- **Subagents and background agents never alert** — `helpers.sh` filters
  `/subagents/` transcripts and sessions with `pendingBackgroundAgentCount ≥ 1`.
- **Hooks are `async`** (except `play-sound-if-unfocused.sh`, which is
  synchronous) — they must never block; all guards `exit 0` cheaply when not
  applicable.
- **Reloading tmux config** (`prefix + r`) re-registers the alert-clear hooks; a
  stuck flag from before the fix clears the next time you view its window, or
  immediately with `tmux set-option -uw -t <window_id> @claude_waiting_unfocused`.
- **`tmux-clear-claude-alert` is a new file** — a fresh `stow` (or a manual
  symlink into `~/.local/bin`) is needed after pulling, or the hooks silently
  no-op.
```
