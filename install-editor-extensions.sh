#!/bin/bash
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
editor=''
dry_run=false
extra=false
for arg in "$@"; do
  case "$arg" in
    --editor=code|--editor=cursor|--editor=windsurf) editor=${arg#*=} ;;
    --dry-run) dry_run=true ;;
    --extra) extra=true ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
[[ -n $editor ]] || { echo 'Specify --editor=code|cursor|windsurf' >&2; exit 2; }
editor_bin=$(command -v "$editor" || true)
if [[ -z $editor_bin ]]; then
  case "$editor" in
    code) editor_bin='/Applications/Visual Studio Code.app/Contents/Resources/app/bin/code' ;;
    cursor) editor_bin='/Applications/Cursor.app/Contents/Resources/app/bin/cursor' ;;
    windsurf) editor_bin='/Applications/Windsurf.app/Contents/Resources/app/bin/windsurf' ;;
  esac
fi
if ! "$dry_run" && [[ ! -x $editor_bin ]]; then echo "Install $editor and enable its CLI first." >&2; exit 1; fi
lists=("$ROOT/editors/extensions.txt")
if "$extra"; then lists+=("$ROOT/editors/extensions-extra.txt"); fi
for list in "${lists[@]}"; do
  while IFS= read -r extension; do
    [[ -z $extension || $extension == \#* ]] && continue
    printf '%s --install-extension %s\n' "$editor" "$extension"
    if ! "$dry_run"; then "$editor_bin" --install-extension "$extension"; fi
  done < "$list"
done
