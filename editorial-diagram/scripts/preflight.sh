#!/bin/sh
# Compatibility for existing shell callers. The skill itself only needs Python.
if [ "$(uname -s)" = Darwin ]; then
  export PATH="$PATH:/opt/homebrew/bin:/usr/local/bin"
fi
if ! command -v python3 >/dev/null 2>&1; then
  echo 'python=missing'
  exit 1
fi
exec python3 -B "$(dirname "$0")/preflight.py" "$@"
