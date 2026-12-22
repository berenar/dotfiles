################################### ENVIRONMENT ####################################

# Locale
export LANG=en_US.UTF-8

# Editors
export EDITOR="nvim"
export VISUAL="nvim"

# Android Studio
export ANDROID_HOME=~/Library/Android/sdk
export ANDROID_SDK_ROOT=$HOME/Library/Android/sdk
export JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home

################################### PATH EXPORTS ###################################

typeset -U path PATH
path=(
  "$HOME/.opencode/bin" /usr/local/bin
  "$path[@]" /opt/homebrew/bin /opt/homebrew/sbin
  "$ANDROID_HOME"/{emulator,tools,tools/bin,platform-tools,cmdline-tools/latest/bin}
  "$HOME/Development/flutter/bin"
)

################################### CUSTOM VARIABLES ###############################

export Z="$HOME/.zshrc"
export N="$HOME/.config/nvim"
export A="$HOME/.aws/config"

################################### ZSH OPTIONS ####################################

setopt prompt_subst
unsetopt share_history

################################### PROMPT #########################################

PROMPT='%F{140}%~%F{blue} $(git_branch_name)%F{yellow} $(git_tag)%F{reset}'

################################### COMPLETION #####################################

autoload -Uz compinit
compinit

export CARAPACE_BRIDGES='zsh,fish,bash,inshellisense' # optional
zstyle ':completion:*' format $'\e[2;37mCompleting %d\e[m'
(( $+commands[carapace] )) && source <(carapace _carapace)

################################### KEY BINDINGS ###################################

# Force emacs keymap. Without this, zsh auto-selects vi mode because EDITOR=nvim,
# which makes ESC enter vi-command mode (h/j/k/l navigation).
bindkey -e

autoload -Uz edit-command-line
zle -N edit-command-line
bindkey '^X^E' edit-command-line

autoload -U history-search-end
zle -N history-beginning-search-backward-end history-search-end
zle -N history-beginning-search-forward-end history-search-end
bindkey "^[[A" history-beginning-search-backward-end
bindkey "^[[B" history-beginning-search-forward-end

################################### ALIASES ########################################

# General
alias 'cd..'='cd_up'
alias o="opencode"
alias a="opencode --continue"
alias claude="CLAUDE_CONFIG_DIR=~/.claude-mvst $HOME/.local/bin/claude"
alias claude-mvst="CLAUDE_CONFIG_DIR=~/.claude-mvst $HOME/.local/bin/claude"
alias ccusage-mvst="CLAUDE_CONFIG_DIR=$HOME/.claude-mvst npx ccusage@latest claude"
alias t="tmux a"
alias l="lazygit"
alias v="nvim"
alias y="yarn"
alias b="bun"
alias p="pnpm"
alias f="flutter"

# Git
alias g="git"
alias gcl=gclone_cd
alias gr="g restore"
alias grs="g restore --staged"
alias gs=" g status"
alias gb="g branch"
alias gd="g diff && g diff --cached"
alias gch="g checkout"
alias gp="g pull --rebase"
alias gf="g fetch"
alias gfp="gf --prune"
alias gl="g log"
alias glt="gl --all --oneline --decorate-refs=refs/heads --graph"
alias glto="git log --graph --oneline --abbrev-commit --decorate  --first-parent"
alias gchp="g cherry-pick"
alias ga="g add"
alias gc="g commit"
alias gcm="gc -m"
alias gca="gc --amend"
alias gcan="gca --no-edit"
alias gm="g merge"
alias gu="g reset --soft HEAD~1"
alias gph="g push"
alias gpr="gh pr view --web"

# SSH
alias raspberri="ssh -i $HOME/.ssh/raspberri.pem berenar@raspberrypizero2w.local"

################################### FUNCTIONS ######################################

mkcdir() {
  mkdir -p -- "$1" &&
    cd -P -- "$1"
}

zmodload zsh/datetime
precmd() {
  strftime -s cdate '%d-%m-%Y' "$EPOCHSECONDS"
}

gclone_cd() {
  git clone "$1" && cd "$(basename "$1" .git)"
}

git_branch_name() {
  local branch head
  if branch=$(git symbolic-ref --quiet HEAD 2>/dev/null); then
    branch=${branch#refs/heads/}
    print -r -- "(${branch//\%/%%})"
  elif head=$(git rev-parse --short HEAD 2>/dev/null); then
    print -r -- "(detached $head)"
  fi
}

git_tag() {
  local tags
  tags=$(git tag --points-at HEAD 2>/dev/null)
  [[ -n $tags ]] && print -r -- "#(${tags//\%/%%})"
}

function cd_up() {
  local levels=${1-1} destination=$PWD
  [[ $levels == <1-> && $# -le 1 ]] || return 1
  while [[ $destination != / ]] && (( levels-- )); do
    destination=${destination:h}
  done
  cd -- "$destination"
}

function vpn-connect {
  /usr/bin/env osascript <<-EOF
tell application "System Events"
        tell current location of network preferences
                set VPN to service "MVST VPN"
                if exists VPN then connect VPN
                repeat while (current configuration of VPN is not connected)
                    delay 1
                end repeat
        end tell
end tell
EOF
}

function vpn-disconnect {
  /usr/bin/env osascript <<-EOF
tell application "System Events"
        tell current location of network preferences
                set VPN to service "MVST VPN"
                if exists VPN then disconnect VPN
        end tell
end tell
return
EOF
}

################################### EXTERNAL SOURCES ###############################

# Load secrets
[ -f ~/.zsh_secrets ] && source ~/.zsh_secrets

# FZF
[ -f ~/.fzf.zsh ] && source ~/.fzf.zsh

export PATH="$HOME/.local/bin:$PATH"

################################### NVM ############################################

export NVM_DIR="$HOME/.nvm"
[[ -n $XDG_CONFIG_HOME ]] && NVM_DIR="$XDG_CONFIG_HOME/nvm"
if [[ -s "$NVM_DIR/nvm.sh" ]]; then
  if [[ $NVM_BIN == "$NVM_DIR"/versions/node/*/bin && $commands[node] == "$NVM_BIN/node" ]]; then
    source "$NVM_DIR/nvm.sh" --no-use
  else
    source "$NVM_DIR/nvm.sh"
  fi
elif [[ -s /opt/homebrew/opt/nvm/nvm.sh ]]; then
  source /opt/homebrew/opt/nvm/nvm.sh
fi

if (( $+functions[nvm_find_nvmrc] )); then
  autoload -Uz add-zsh-hook

  load-nvmrc() {
    local dir=$PWD
    while [[ $dir != / && ! -f $dir/.nvmrc ]]; do
      dir=${dir:h}
    done

    if [[ ! -f $dir/.nvmrc ]]; then
      [[ -n $active_nvmrc ]] || return 0
      unset active_nvmrc active_nvm_version active_nvm_bin
      nvm use default
      return
    fi

    local requested=$(<"$dir/.nvmrc")
    if [[ $active_nvmrc == "$dir" && $active_nvm_version == "$requested" && $active_nvm_bin == "$NVM_BIN" ]]; then
      return 0
    fi
    if ! nvm use --silent; then
      print -u2 "Cannot activate $dir/.nvmrc. Run nvm install if the version is missing."
      return 1
    fi
    active_nvmrc=$dir
    active_nvm_version=$requested
    active_nvm_bin=$NVM_BIN
  }

  add-zsh-hook chpwd load-nvmrc
  load-nvmrc
fi

################################### ZOXIDE #########################################

(( $+commands[zoxide] )) && eval "$(zoxide init zsh)"

# bun completions
[ -s "$HOME/.bun/_bun" ] && source "$HOME/.bun/_bun"

# Added by Antigravity
export PATH="$HOME/.antigravity/antigravity/bin:$PATH"
# pnpm
export PNPM_HOME="$HOME/Library/pnpm"
path=("$PNPM_HOME/bin" "$path[@]")

# Pick the Vercel account per project, must stay first on PATH
path=("$HOME/.local/libexec/vercel-accounts" "$path[@]")
