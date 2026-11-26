#!/bin/bash
set -euo pipefail
# The caller records this step and refreshes its own PATH after it completes.
if command -v brew >/dev/null 2>&1; then
  echo 'Homebrew is already installed.'
  exit 0
fi
for brew_bin in /opt/homebrew/bin/brew /usr/local/bin/brew; do
  if [[ -x "$brew_bin" ]]; then
    echo "Using existing Homebrew: $brew_bin"
    exit 0
  fi
done
installer=$(mktemp "${TMPDIR:-/tmp}/my-env-homebrew.XXXXXX")
trap 'rm -f "$installer"' EXIT
# Do not execute a partial download; preserve the official interactive prompts.
curl --fail --show-error --silent --location \
  https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh --output "$installer"
/bin/bash "$installer"
