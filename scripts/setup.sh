#!/bin/bash
set -euo pipefail
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
command -v python3 >/dev/null 2>&1 || { echo 'Python 3.9+ is required; install Command Line Tools first.' >&2; exit 1; }
exec python3 -B "$ROOT/scripts/setup_runner.py" "$@"
