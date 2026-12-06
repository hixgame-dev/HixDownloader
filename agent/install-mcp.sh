#!/usr/bin/env bash
# Install a private stdio MCP server, not a login item or network service.
set -euo pipefail
umask 077
case "${1:-}" in
  codex|hermes|both) client="$1" ;;
  *) printf 'Usage: bash agent/install-mcp.sh {codex|hermes|both}\n' >&2; exit 2 ;;
esac
src="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
dest="$HOME/.local/share/hixdownloader-mcp"
name=hixdownloader
command -v python3 >/dev/null || { echo 'Python 3.10+ is required (brew install python).' >&2; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo 'Python 3.10+ is required.' >&2; exit 1; }
for tool in ffmpeg ffprobe; do
  command -v "$tool" >/dev/null || { echo 'FFmpeg and ffprobe are required (brew install ffmpeg).' >&2; exit 1; }
done
if ! command -v yt-dlp >/dev/null && [ ! -x "$HOME/Developer/HixDownloader/vendor/yt-dlp" ]; then
  echo 'yt-dlp is required (brew install yt-dlp node).' >&2; exit 1
fi
if ! command -v node >/dev/null && ! command -v deno >/dev/null; then
  echo 'A supported JavaScript runtime such as Node is required (brew install node).' >&2; exit 1
fi

use_codex=false; use_hermes=false
case "$client" in codex) use_codex=true ;; hermes) use_hermes=true ;; both) use_codex=true; use_hermes=true ;; esac
if "$use_codex"; then command -v codex >/dev/null || { echo 'Codex is not installed.' >&2; exit 1; }; fi
if "$use_hermes"; then command -v hermes >/dev/null || { echo 'Hermes is not installed.' >&2; exit 1; }; fi
py="$dest/venv/bin/python"
entry="$dest/hixdownloader-mcp.py"

codex_exists=false; hermes_exists=false
if "$use_codex"; then
  codex_list="$(codex mcp list --json)"
  if printf '%s' "$codex_list" | python3 -c 'import json,sys; sys.exit(not any(s.get("name")=="hixdownloader" for s in json.load(sys.stdin)))'; then
    printf '%s' "$codex_list" | python3 -c 'import json,sys; s=next(s for s in json.load(sys.stdin) if s["name"]=="hixdownloader"); t=s.get("transport",{}); sys.exit(not (s.get("enabled") and t.get("command")==sys.argv[1] and t.get("args")==[sys.argv[2]]))' "$py" "$entry" ||
      { echo 'A different or disabled hixdownloader MCP entry already exists in Codex. No settings were overwritten.' >&2; exit 1; }
    codex_exists=true
  fi
fi
if "$use_hermes"; then
  hermes_list="$(hermes mcp list)"
  if printf '%s\n' "$hermes_list" | grep -E '^[[:space:]•*+-]*hixdownloader([[:space:](:]|$)' >/dev/null; then
    echo 'A hixdownloader MCP entry already exists in Hermes. No settings were overwritten. Run hermes mcp test hixdownloader if it is already installed.' >&2
    exit 1
  fi
fi
if [ -L "$dest" ] || { [ -e "$dest" ] && [ ! -f "$dest/.hixdownloader-mcp" ]; }; then
  echo 'The target folder already exists and is not marked as a HixDownloader MCP install.' >&2; exit 1
fi
mkdir -p "$dest"
touch "$dest/.hixdownloader-mcp"
[ -x "$py" ] || python3 -m venv "$dest/venv"
"$py" -m pip --disable-pip-version-check install 'mcp==2.3.0'
for name_to_copy in hixdownloader-mcp.py hixdownloader-cli.py; do
  install -m 600 "$src/$name_to_copy" "$dest/.$name_to_copy.new"
  mv -f "$dest/.$name_to_copy.new" "$dest/$name_to_copy"
done

if "$use_codex" && ! "$codex_exists"; then codex mcp add "$name" -- "$py" "$entry"; fi
if "$use_hermes" && ! "$hermes_exists"; then
  # Hermes versions with interactive discovery ask whether to enable these two tools.
  printf 'y\n' | hermes mcp add "$name" --command "$py" --args "$entry"
  hermes mcp test "$name"
fi
printf 'Installed HixDownloader MCP locally. Start a fresh agent session.\n'
