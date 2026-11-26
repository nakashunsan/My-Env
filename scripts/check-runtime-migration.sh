#!/bin/bash
set -euo pipefail
# Conservative read-only preflight: never edit the user's runtime initialization.
conf=${XDG_CONFIG_HOME:-$HOME/.config}
found=false
for directory in "${NODENV_ROOT:-$HOME/.nodenv}" "${PYENV_ROOT:-$HOME/.pyenv}"; do
  if [[ -d $directory ]]; then echo "Existing runtime directory: $directory" >&2; found=true; fi
done
for file in "${ZDOTDIR:-$HOME}/.zshrc" "${ZDOTDIR:-$HOME}/.zprofile" "${ZDOTDIR:-$HOME}/.zshenv" "$conf/fish/config.fish" "$conf"/fish/conf.d/*.fish; do
  [[ -f $file ]] || continue
  if grep -Eq 'nodenv|pyenv|NODENV|PYENV' "$file"; then
    echo "Review runtime initialization in: $file" >&2; found=true
  fi
done
if "$found"; then
  echo 'Migration required: see docs/runtime-migration.md. No automatic switching.' >&2
  exit 1
fi
# Do not silently override other mise defaults. Our own drop-in is safe to rerun.
for file in "$conf"/mise/*.toml "$conf"/mise/conf.d/*.toml "$HOME/.mise.toml" "$HOME/mise.toml" "$HOME/.tool-versions"; do
  [[ -f $file && $file != "$conf/mise/conf.d/my-env.toml" ]] || continue
  echo "Existing mise configuration: $file. Review docs/runtime-migration.md first." >&2
  exit 1
done
if [[ -n ${MISE_CONFIG_DIR:-}${MISE_GLOBAL_CONFIG_FILE:-}${MISE_CONFIG_FILE:-} ]]; then
  echo 'Custom mise config environment detected; use the manual migration procedure.' >&2; exit 1
fi
