# HixDownloader MCP for macOS

The optional MCP server exposes **download_video** (MP4/MP3 in Downloads) and **prepare_video** (a local MP4, timestamped JPEGs and optional audio for inspection). Both call the same CLI. The desktop app and standalone CLI do not need to be replaced.

## Install for your agent

On a Mac with Homebrew and Codex or Hermes installed:

```sh
brew install python yt-dlp ffmpeg node
git clone https://github.com/hixgame-dev/HixDownloader.git
cd HixDownloader
bash agent/install-mcp.sh codex  # or: hermes, both
```

Read the script before running it. It installs the pinned Python MCP SDK in an isolated environment in your home folder and registers the local server with the selected agent. It uses no account, token, login item, or listening port. It does not install the GUI app. In a fresh session check `/mcp` in Codex, or use `hermes mcp test hixdownloader` in a terminal. If your agent times out on long calls, allow at least 155 seconds for this server in the client MCP settings, or choose a lower resolution.

Try: “download [youtube link] as mp3”, or “youtube acilmazsa yerelden incele; indirmene izin veriyorum: [link]”. Use only content you are allowed to download. The optional [skill](SKILL.md) helps the agent choose between the tools and keep its normal browser-first workflow. The server prepares files; tool-equipped agents can inspect them locally. It does not transcribe speech.

## What happens when the computer is off?

This is a local `stdio` process, not a continuously running service. The agent launches it as needed (some clients launch it when the session starts). After a call it waits for the next request, and the agent normally closes it at session shutdown. It cannot work while the Mac is off and does not automatically resume interrupted jobs after a restart. Each user runs their own installation; no download passes through another user's Mac.

## Remove the integration

Run `codex mcp remove hixdownloader` and/or `hermes mcp remove hixdownloader`, as applicable. This removes the connection, not downloaded files. The optional server files remain under `~/.local/share/hixdownloader-mcp` and may be removed separately.
