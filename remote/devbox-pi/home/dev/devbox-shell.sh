# devbox: PATH and secrets
export PATH="$HOME/.local/bin:$HOME/.local/share/fnm/aliases/default/bin:$PATH"
[ -f "$HOME/.config/devbox/claude.env" ] && . "$HOME/.config/devbox/claude.env"
