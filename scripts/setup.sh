#!/bin/bash
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
# This entry point must work before developer tools (and Python) are installed.
dry_run=false
recovery=false
expect_id=false
extra_extensions=false
editor=none
for arg in "$@"; do
  if "$expect_id"; then expect_id=false; continue; fi
  case "$arg" in
    --dry-run) dry_run=true ;;
    --recover) recovery=true; expect_id=true ;;
    --resume) expect_id=true ;;
    --editor=code|--editor=cursor|--editor=windsurf|--editor=none) editor=${arg#*=} ;;
    --extra-extensions) extra_extensions=true ;;
    --light|--full|--upgrade|--with-python|--with-npm|--config-only) ;;
    --help|-h)
      echo 'Usage: bootstrap.sh [--light|--full] [--dry-run] [--upgrade] [--with-python] [--with-npm] [--editor=code|cursor|windsurf|none] [--extra-extensions]'
      echo 'Recovery: bootstrap.sh --resume RUN_ID | --recover RUN_ID'
      exit 0 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done
if "$expect_id"; then echo 'Missing run ID' >&2; exit 2; fi
if "$extra_extensions" && [[ $editor == none ]]; then
  echo '--extra-extensions requires --editor=code|cursor|windsurf' >&2; exit 2
fi
if ! "$recovery"; then
  [[ $(uname -s) == Darwin ]] || { echo 'macOS only' >&2; exit 1; }
  if ! xcode-select -p >/dev/null 2>&1; then
    if "$dry_run"; then
      echo '+ xcode-select --install (if Command Line Tools are missing)'
      echo 'After developer tools: install Homebrew if missing, then runtimes, packages and configuration.'
      exit 0
    fi
    echo 'Opening the Command Line Tools installer...'
    if ! xcode-select --install; then
      echo 'The installer could not be opened (it may already be running). Check Software Update.' >&2
    fi
    echo 'Complete installation in the macOS dialog, then rerun the same bootstrap command.'
    echo 'No Homebrew, packages or shell settings have been changed by My-Env.'
    exit 2
  fi
fi
command -v python3 >/dev/null 2>&1 || { echo 'Python 3.9+ is required; finish Command Line Tools installation first.' >&2; exit 1; }
exec python3 -B "$ROOT/scripts/setup_runner.py" "$@"
