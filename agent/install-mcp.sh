#!/usr/bin/env sh
# Compatibility wrapper for previous macOS/Linux install instructions.
set -eu
exec python3 "$(dirname "$0")/install.py" "$@"
