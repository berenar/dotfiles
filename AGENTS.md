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

### Current Packages

agents, claude, codex, finicky, git, kitty, lazydocker, lazygit, memlog, nvim, nvim-reaper, opencode, raycast, ssh, tmux, xbar, zshrc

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

---

## Git Conventions

### Commit Message Format

This repository uses **conventional commits**.

---

## File Operations

### Deleting Files

Use `trash` for files that a human created or edited (allows recovery). Use `rm` for
files that an agent created and for generated files that git ignores:

```bash
# Human files
trash ~/.config/old-app

# Dependencies, build output, agent temp files
rm -rf node_modules
```

### Protected Files

Never modify these files directly:

- `.env` files (anywhere in the repo)
- `.zsh_secrets` (contains private tokens/keys)

---

## Sensitive Information

### Gitignored Files

These patterns are ignored and should stay that way:

```
.DS_Store
**/.env
.zsh_secrets
/dotfiles/lazygit/Library/Application Support/lazygit/state.yml
```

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

How each agent picks these up:

| Agent       | Skills                          | Commands                                  | Instructions                               |
| ----------- | ------------------------------- | ----------------------------------------- | ------------------------------------------ |
| Claude Code | `.claude/skills` symlink        | `.claude/commands` symlink                | `@~/.agents/instructions/*` in `CLAUDE.md` |
| OpenCode    | reads `~/.agents/skills` native | `.config/opencode/command` symlink        | `instructions` array in `opencode.jsonc`   |
| Codex       | reads `~/.agents/skills` native | `.codex/prompts` symlink                  | generated `~/.codex/AGENTS.md` (see below) |

New skills and commands added under `.agents/` are picked up by all agents
automatically (restart the agent — they load at session start). No per-item
symlinks are needed; the `skills`/`commands` directories are symlinked whole.

Codex has no include syntax for `AGENTS.md`, so `dotfiles/codex/.codex/AGENTS.md`
is generated by concatenating the instruction files. After editing anything in
`.agents/instructions/`, regenerate it:

```bash
bash scripts/build-codex-agents-md.sh
```

Command files use frontmatter keys from both agents (`description`, `agent`);
each agent ignores keys it doesn't know. Keep command bodies agent-neutral.

---

## OpenCode Plugin Development

The `dotfiles/opencode/.config/opencode/` directory contains TypeScript plugins.

### Plugin Structure

```
dotfiles/opencode/.config/opencode/
  plugin/           # TypeScript plugins
  command/          # Symlink to ../../agents/.agents/commands
  opencode.jsonc    # Main configuration (instructions point to ~/.agents/instructions)
```

### Plugin Style (TypeScript)

When modifying plugins:

- Use `async/await` over promise chains
- Use named imports: `import { foo } from "bar"`
- Use `const` over `let`
- No `any` type - use proper types or `unknown`
- No code comments

---

## Directory Structure

```
dotfiles/
  Brewfile              # Homebrew packages
  README.md             # User documentation
  scripts/
    macos-config.sh     # macOS system preferences
  remote/
    devbox-pi/          # Files for the Raspberry Pi dev box (NOT a stow package, see docs/devbox-pi.md)
  dotfiles/             # Stow packages directory
    agents/             # Stow package (shared agent config: skills, commands, instructions)
    claude/             # Stow package (Claude Code)
    codex/              # Stow package (Codex CLI)
    git/                # Stow package
    kitty/              # Stow package
    lazydocker/         # Stow package
    lazygit/            # Stow package
    nvim/               # Stow package (LazyVim)
    opencode/           # Stow package (AI agent config)
    ssh/                # Stow package
    tmux/               # Stow package
    zshrc/              # Stow package
```
