# AGENTS.md

This file provides guidance for AI coding agents working in this repository.

---

## Repository Overview

This is a **macOS machine setup repository** containing:

- **Dotfiles** managed with [GNU Stow](https://www.gnu.org/software/stow/)
- **Packages** via Homebrew (Brewfile)
- **System preferences** via shell script

Run the isolated shell and bootstrap tests with `python3 -B -m unittest discover -s tests`.

---

## Quick Reference Commands

### Full bootstrap on a new machine

```bash
bash scripts/bootstrap.sh
```

This installs Homebrew, runs `brew bundle`, stows every package under `dotfiles/`, fixes `~/.ssh/config` perms to `600`, preserves running tmux sessions, and applies macOS defaults.

### Package Management

```bash
# Install all packages from Brewfile
brew bundle

# Regenerate Brewfile from currently installed packages
brew bundle dump --force --no-restart --no-vscode
```

### Dotfiles Management

Stow packages are located in the `dotfiles/` subdirectory.

```bash
# Apply a dotfile package (creates symlinks to home directory)
stow -d dotfiles -t ~ <package>

# Remove a dotfile package
stow -d dotfiles -t ~ -D <package>

# Preview what stow would do (dry run)
stow -d dotfiles -t ~ -n -v <package>
```

### macOS Configuration

```bash
# Apply macOS system preferences
bash scripts/macos-config.sh
```

---

## Stow Package Structure

Each stow package is a directory inside `dotfiles/`. The internal structure mirrors
the home directory layout.

### Adding New Dotfiles

To add a new config file to the repository:

1. Create a directory inside `dotfiles/` matching the application name
2. Inside, recreate the path from home directory
3. Move the config file into this structure
4. Run `stow -d dotfiles -t ~ <package>` to create the symlink

Example: Adding `~/.config/foo/config.yml`

```
dotfiles/
  foo/
    .config/
      foo/
        config.yml
```

### Finicky

After editing `.finicky.js` in this repo, restart Finicky to pick up changes —
the stowed symlink breaks its file watcher:

```bash
pkill -x Finicky && open -a Finicky
```

### Claude Code

Configure Claude Code (env vars, plugin dirs, permissions, model) in
`dotfiles/claude/.claude/settings.json`, not in `.zshrc`. `~/.claude-mvst`
symlinks to it. Put env vars that only Claude Code needs in its `env` block.

Register user-scoped MCP servers in `scripts/claude-mcp-servers.sh`, not with a
one-off `claude mcp add`. They live in `~/.claude-mvst/.claude.json`, which is
not tracked. Keep credential and OAuth client files out of this repo (for
example in `~/.config/gcloud/`) and only reference their paths.

### Remote T3 Code machines

Remote machines do not use `bootstrap.sh`. `scripts/agent-config-sync.sh` pulls `main` every hour with launchd, links the instructions, skills, agents and hooks, and writes `~/.claude/settings.json` with the home folder of that machine. A push to `main` is enough to update them. New threads use the new config.

Install it once per machine. It needs no admin rights:

```bash
git clone https://github.com/berenar/dotfiles.git ~/dotfiles
bash ~/dotfiles/scripts/agent-config-sync.sh install
```

`~/dotfiles` on these machines is a copy. Do not commit there: a local commit stops the updates. The log is `~/Library/Logs/agent-config-sync.log`. To apply a push right away, run `bash ~/dotfiles/scripts/agent-config-sync.sh` on that machine.

---

## Git Conventions

### Commit Message Format

This repository uses **conventional commits**.

---

## File Operations

### Protected Files

Never modify these files directly:

- `.env` files (anywhere in the repo)
- `.zsh_secrets` (contains private tokens/keys)

---

## Sensitive Information

### Privacy Considerations

When adding configs that reference personal or work-related identifiers:

- Rename or anonymize identifiers before committing
- Use generic names (e.g., `clbrt-*` instead of full company names)

---

## Shell Script Style

Shell scripts in this repository follow these conventions:

### Format

- Shebang: `#!/bin/bash`
- Use `shfmt` for formatting (included in Brewfile)
- Section separators with comment blocks

---

## Agent-Agnostic Config (`dotfiles/agents/.agents/`)

Everything shared between coding agents lives in the `agents` stow package,
following the `.agents` cross-agent convention (stowed to `~/.agents/`):

```
dotfiles/agents/.agents/
  skills/          # Agent Skills (SKILL.md format) - one dir per skill
  commands/        # Slash commands / prompts (markdown)
  instructions/    # Global system instructions (markdown)
```

Claude's `dotfiles/claude/.claude/CLAUDE.md` lists the shared instruction files in load order. Add each new instruction there once. Run `bash scripts/build-codex-agents-md.sh` after changing imports or shared instructions. Codex and OpenCode read the generated `~/.codex/AGENTS.md`.

Claude links `skills` and `commands` to the shared directories. OpenCode reads skills directly and links `command`. Codex reads skills directly and links `prompts`. Restart agents after adding skills or commands. Use both `description` and `agent` in command frontmatter and keep command bodies agent-neutral.

## OpenCode

TypeScript plugins live in `dotfiles/opencode/.config/opencode/plugin/`. The config is `opencode.jsonc` in the parent directory.

## Raspberry Pi

`remote/devbox-pi/` holds files for the Pi outside Stow. See `docs/devbox-pi.md`.
