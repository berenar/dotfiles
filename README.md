# Bernat's dotfiles, packages & config

This repository aims to make the setup of a new machine extremely easy. It contains everything needed to set it up:

- Packages via Homebrew.
- Dotfiles managed with [stow](https://www.gnu.org/software/stow/stow.html).
- System preferences for macOS via a simple shell script.

This set up was inspired by [this blogpost](https://typecraft.dev/tutorial/never-lose-your-configs-again).

## Quick start (new machine)

```bash
git clone git@github.com:berenar/dotfiles.git ~/dotfiles
bash ~/dotfiles/scripts/bootstrap.sh
```

The bootstrap script installs Homebrew (if missing), runs `brew bundle`, stows every package, fixes `~/.ssh/config` permissions, preserves running tmux sessions, and applies macOS defaults.

On a fresh install, bootstrap links individual files inside `~/.ssh`, `~/.claude`, and `~/.codex`. Existing directory symlinks are left in place. Move conflicting files in `~/.claude-mvst` aside before rerunning bootstrap.

Zsh selects installed Node versions from the nearest `.nvmrc`. If a version is missing, review the file and run `nvm install` in the project.

Run `python3 -B -m unittest discover -s tests` with GNU Stow installed to check bootstrap and zsh in temporary home directories.

## Requirements

- [Homebrew](https://brew.sh/) for managing packages.
- [GNU Stow](https://www.gnu.org/software/stow/stow.html) for managing the dotfile symlinks (this is included in the `Brewfile`).

## Packages

This repository includes a `Brewfile` for managing packages using Homebrew.
The casks list assumes you use macOS.

To install the packages listed, run the following command from the directory containing the `Brewfile`:

```bash
brew bundle
```

To regenerate the `Brewfile` with your currently installed packages:

```bash
brew bundle dump --force --no-restart --no-vscode
```

## Dotfiles

Dotfiles are stored in the `dotfiles/` subdirectory and managed with GNU Stow.

## Dotfiles Packages

This repository manages the following dotfiles packages:

- [kitty](https://github.com/kovidgoyal/kitty) - A fast, feature-rich, and GPU-based terminal emulator.
- [lazydocker](https://github.com/jesseduffield/lazydocker) - A simple terminal UI for Docker.
- [lazygit](https://github.com/jesseduffield/lazygit) - A simple terminal UI for Git.
- [nvim](https://github.com/neovim/neovim) - Hyperextensible Vim-based text editor.
- [tmux](https://github.com/tmux/tmux) - A terminal multiplexer.
- [opencode](https://github.com/anomalyco/opencode) - The open source AI coding agent.
- [claude](https://claude.com/claude-code) - Claude Code CLI configuration.
- [t3code](https://github.com/pingdotgg/t3code) - T3 Code keybindings and settings. The rest of `~/.t3` holds secrets and runtime data, never commit it.
- [vercel](https://vercel.com/docs/cli) - Wrapper that picks the Vercel account per project: `berenar` for projects linked to `berenar-projects`, the default login for the rest. For a project that is not linked yet, pass `-Q ~/.config/vercel-berenar`.

See [docs/claude-code-tmux.md](docs/claude-code-tmux.md) for the Claude Code ↔ tmux monitoring integration (live monitor and status-bar alerts driven by Claude Code hooks).

### Add

To add new dotfiles, move them into `dotfiles/<app>/` matching the application name (e.g., `.config/nvim/` → `dotfiles/nvim/.config/nvim/`).

### Apply

To apply existing dotfiles: run the stow command to create symlinks in your home directory.

```bash
stow -d dotfiles -t ~ <application>
```

## macOS Configuration

This repository includes a script to apply preferred macOS system settings.

To apply the settings:

```bash
bash scripts/macos-config.sh
```

## Remote Access (desk machine)

For a MacBook that lives on a desk (lid closed, external display, AC power) and
needs to stay reachable from the phone over SSH:

```bash
bash scripts/macos-remote-access.sh
```

Configures power management (no idle sleep on AC), enables Remote Login, and
checks Tailscale is installed. Pair with the Termius app on the phone.

## Remote dev box (Raspberry Pi)

The Raspberry Pi at home runs T3 Code agent threads and worktrees, so they do not use the RAM of the Mac. It runs as a sandboxed user with a 1 GB RAM limit, next to Home Assistant.

- Guide, limits, rebuild steps and rollback: [docs/devbox-pi.md](docs/devbox-pi.md).
- Files that go on the Pi: [remote/devbox-pi/](remote/devbox-pi/). This folder is not a stow package.
- Log in: `ssh devbox-pi`.
