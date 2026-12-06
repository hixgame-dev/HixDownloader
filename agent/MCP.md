# HixDownloader MCP

The same CLI and local MCP work on Windows (64-bit), macOS (Intel and Apple Silicon), and Linux (64-bit). The macOS desktop app is separate and is still provided only for Apple Silicon.

## Install for your agent

Install Python 3.11+, FFmpeg (including ffprobe), and Node.js 22+ or Deno 2.3+ in the environment where your agent actually runs. A Windows agent running inside WSL uses the Linux installation. Keep the CLI, MCP client and local media in the same environment.

From a checked-out copy of this repository, run the appropriate command:

- Windows PowerShell: `py -3 agent/install.py codex`
- macOS or Linux: `python3 agent/install.py codex`

Replace `codex` with `hermes`, `both`, or `cli` for a standalone install. The installer detects the OS and Python architecture, creates an isolated environment, installs yt-dlp with its JavaScript support and the MCP SDK, and registers the selected agent. It prints the installed native CLI path. No login, remote server, or administrator changes are made by default.

Add `--plan` to see the detected platform and any missing package commands without making changes. Add `--install-deps` if you want the installer to install missing FFmpeg/Node with Homebrew or WinGet. The Linux package manager may need an administrator; the installer never runs sudo. Handle package manager prompts and then rerun in a fresh shell if newly installed executables aren't found.

Common prerequisites:

- macOS: `brew install python ffmpeg node`.
- Windows: install Python 3.11+ from python.org or WinGet. For the other packages use `winget install --exact --id Gyan.FFmpeg` and `winget install --exact --id OpenJS.NodeJS.LTS`.
- Debian/Ubuntu: install `python3`, `python3-venv`, `ffmpeg`, and a supported Node.js 22+ or Deno 2.3+ release. Other distributions can use their own package manager. If your distribution ships an older Node, choose a supported Node or Deno build.

In a fresh agent session confirm `download_video` and `prepare_video` via `/mcp` in Codex or `hermes mcp test hixdownloader`. If a long download times out, raise the client tool timeout for this MCP to 160 seconds or request a lower resolution. The installer adds [the skill](SKILL.md); it leaves an existing unmanaged/customized skill untouched and reports its location.

## What happens when the computer is off?

The agent starts this local stdio process; there is no permanent service or listening port. It waits between calls and normally stops when the session exits. It cannot run while the computer is off and interrupted jobs do not automatically resume.

## Uninstall

Use `codex mcp remove hixdownloader` or `hermes mcp remove hixdownloader`. The installer prints the separate local installation folder; you can remove it and the HixDownloader skill when no longer needed, without touching saved downloads.
