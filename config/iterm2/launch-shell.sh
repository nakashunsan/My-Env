#!/bin/sh
# Use a login fish without changing the account's login shell.
for fish_bin in /opt/homebrew/bin/fish /usr/local/bin/fish; do
  if [ -x "$fish_bin" ]; then exec "$fish_bin" -l; fi
done
if command -v fish >/dev/null 2>&1; then exec fish -l; fi
printf '%s\n' 'My-Env: fish is not installed; opening zsh. Run bootstrap.sh to install fish.' >&2
exec /bin/zsh -l
