# Shared portable zsh configuration. Machine-specific settings stay in ~/.zshrc.
if ! command -v brew >/dev/null 2>&1; then
  for brew_bin in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [[ -x "$brew_bin" ]]; then
      eval "$("$brew_bin" shellenv)"
      break
    fi
  done
  unset brew_bin
fi
typeset -U path
path=("$HOME/.local/bin" "$HOME/.docker/bin" $path)
if [[ -o interactive ]]; then
  command -v mise >/dev/null 2>&1 && eval "$(mise activate zsh)"
  command -v direnv >/dev/null 2>&1 && eval "$(direnv hook zsh)"
  command -v zoxide >/dev/null 2>&1 && eval "$(zoxide init zsh)"
  command -v starship >/dev/null 2>&1 && eval "$(starship init zsh)"
  alias ls='eza' ll='eza -l' la='eza -la' lt='eza --tree'
fi
autoload -Uz compinit
compinit
