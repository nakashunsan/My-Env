#!/bin/bash
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
case "${1:-}" in
  '') dry_run=false ;;
  --dry-run) dry_run=true ;;
  *) echo 'Usage: bash scripts/install-config.sh [--dry-run]' >&2; exit 2 ;;
esac
if ! "$dry_run"; then bash "$ROOT/scripts/check-runtime-migration.sh"; fi
config_home=${XDG_CONFIG_HOME:-$HOME/.config}
backup_root="${XDG_STATE_HOME:-$HOME/.local/state}/my-env/backups/$(date +%Y%m%d-%H%M%S)-$$"
backup() {
  local target=$1 relative=$2
  if [[ -e $target || -L $target ]]; then
    mkdir -p "$backup_root/$(dirname "$relative")"
    cp -p "$target" "$backup_root/$relative"
    echo "Backup: $backup_root/$relative"
  fi
}
install_file() {
  local source=$1 target=$2 relative=$3
  if [[ -f $target ]] && cmp -s "$source" "$target"; then return; fi
  echo "Install: $target"
  if "$dry_run"; then return; fi
  backup "$target" "$relative"
  mkdir -p "$(dirname "$target")"
  # Replace only managed files, leaving other shell configuration in place.
  local temporary
  temporary=$(mktemp "${target}.tmp.XXXXXX")
  cp "$source" "$temporary"
  chmod 644 "$temporary"
  mv -f "$temporary" "$target"
}
install_file "$ROOT/.mise.toml" "$config_home/mise/conf.d/my-env.toml" mise/conf.d/my-env.toml
install_file "$ROOT/config/starship.toml" "$config_home/starship.toml" starship.toml
for source in "$ROOT"/config/fish/conf.d/*.fish; do
  install_file "$source" "$config_home/fish/conf.d/$(basename "$source")" "fish/conf.d/$(basename "$source")"
done
install_file "$ROOT/config/zsh/my-env.zsh" "$config_home/my-env/my-env.zsh" my-env/my-env.zsh
zshrc="${ZDOTDIR:-$HOME}/.zshrc"
line='[[ -f "${XDG_CONFIG_HOME:-$HOME/.config}/my-env/my-env.zsh" ]] && source "${XDG_CONFIG_HOME:-$HOME/.config}/my-env/my-env.zsh"'
if ! grep -Fqx "$line" "$zshrc" 2>/dev/null; then
  echo "Append managed source to: $zshrc"
  if ! "$dry_run"; then
    backup "$zshrc" zshrc
    mkdir -p "$(dirname "$zshrc")"
    printf '\n%s\n' "$line" >> "$zshrc"
  fi
fi
