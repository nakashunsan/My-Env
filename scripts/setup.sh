#!/bin/bash
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
profile=light
dry_run=false
with_python=false
with_npm=false
upgrade=false
editor=none
extra_extensions=false
for arg in "$@"; do
  case "$arg" in
    --light) profile=light ;;
    --full) profile=full ;;
    --dry-run) dry_run=true ;;
    --with-python) with_python=true ;;
    --with-npm) with_npm=true ;;
    --upgrade) upgrade=true ;;
    --editor=code|--editor=cursor|--editor=windsurf|--editor=none) editor=${arg#*=} ;;
    --extra-extensions) extra_extensions=true ;;
    --help) echo 'Usage: bash scripts/setup.sh [--light|--full] [--dry-run] [--upgrade] [--with-python] [--with-npm] [--editor=code|cursor|windsurf|none] [--extra-extensions]'; exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
run() {
  printf '+'; printf ' %q' "$@"; printf '\n'
  if ! "$dry_run"; then "$@"; fi
}
if "$extra_extensions" && [[ $editor == none ]]; then
  echo '--extra-extensions requires --editor=code|cursor|windsurf' >&2; exit 2
fi
if ! "$dry_run"; then bash "$ROOT/scripts/check-runtime-migration.sh"; fi
[[ $(uname -s) == Darwin ]] || { echo 'macOS only' >&2; exit 1; }
if ! "$dry_run" && ! xcode-select -p >/dev/null 2>&1; then
  echo 'Run xcode-select --install, complete installation, then rerun.' >&2
  exit 1
fi
if ! command -v brew >/dev/null 2>&1; then
  for brew_bin in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [[ -x "$brew_bin" ]]; then eval "$("$brew_bin" shellenv)"; break; fi
  done
fi
if ! command -v brew >/dev/null 2>&1; then
  echo 'Install Homebrew using https://brew.sh/, then rerun.' >&2
  exit 1
fi
# Explicit upgrade mode; normal bootstrap avoids upgrading existing tools.
if "$upgrade"; then run brew update; fi
bundle_options=(--no-upgrade)
if "$upgrade"; then bundle_options=(--upgrade); fi
run brew bundle install --file="$ROOT/Brewfile" "${bundle_options[@]}"
if [[ $profile == full ]]; then
  run brew bundle install --file="$ROOT/Brewfile.full" "${bundle_options[@]}"
fi
# Install versions from the single runtime manifest.
run mise trust "$ROOT/.mise.toml"
run mise -C "$ROOT" install
if "$dry_run"; then
  bash "$ROOT/scripts/install-config.sh" --dry-run
else
  run bash "$ROOT/scripts/install-config.sh"
fi
if "$with_python"; then
  venv="${XDG_DATA_HOME:-$HOME/.local/share}/my-env/venv"
  run mise -C "$ROOT" exec -- python -m venv "$venv"
  run "$venv/bin/python" -m pip install -r "$ROOT/requirements.txt"
fi
if "$with_npm"; then
  while IFS= read -r package; do
    [[ -z $package || $package == \#* ]] && continue
    run mise -C "$ROOT" exec -- npm install --global "$package"
  done < "$ROOT/manifests/npm.txt"
fi
if [[ $editor != none ]]; then
  case "$editor" in
    code) editor_cask=visual-studio-code ;;
    cursor) editor_cask=cursor ;;
    windsurf) editor_cask=windsurf ;;
  esac
  run brew install --cask "$editor_cask"
  editor_args=("--editor=$editor")
  if "$extra_extensions"; then editor_args+=(--extra); fi
  if "$dry_run"; then editor_args+=(--dry-run); fi
  bash "$ROOT/install-editor-extensions.sh" "${editor_args[@]}"
fi
echo 'Setup finished. Open a new terminal; run fish to use the fish environment.'
