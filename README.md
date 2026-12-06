# HixDownloader

An open-source local YouTube downloader. The desktop app offers MP4 resolution, MP3 bitrate, custom output folders, and saved profiles. The command-line and MCP tools are separate options.

## Desktop app

[Download HixDownloader v1.1.0](https://github.com/hixgame-dev/HixDownloader/releases/tag/v1.1.0). Pick the build for your computer:

| Platform | Build | Start the app |
| --- | --- | --- |
| Windows 10/11, x64 | `windows-x64.zip` | Extract the entire folder and run `HixDownloader.exe`. |
| macOS, Intel | `macos-intel.zip` | Extract and open `HixDownloader.app`. |
| macOS, Apple Silicon | `macos-apple-silicon.zip` | Extract and open `HixDownloader.app`. |
| Linux x86-64 desktop, Ubuntu 22.04 or compatible | `linux-x64.tar.gz` | Extract the entire folder and run `./HixDownloader/HixDownloader`. |

The desktop packages do not bundle yt-dlp, FFmpeg, or a JavaScript runtime. Install them once before downloading media:

- **macOS:** `brew install yt-dlp ffmpeg node`
- **Windows:** `winget install --exact --id yt-dlp.yt-dlp`, `winget install --exact --id Gyan.FFmpeg`, and `winget install --exact --id OpenJS.NodeJS.LTS`. Reopen the app after installing.
- **Linux:** Install FFmpeg and Node.js 22+ (or Deno 2.3+) with a supported package source. Install yt-dlp with `pipx install 'yt-dlp[default]'` or use your distribution's current build.

The GUI builds are community releases, not notarized by Apple or signed with a Windows publisher certificate. Check the release and its hashes before opening any package. No login or download server is needed. Only download material you are permitted to download.

### Install the graphical app with your agent

```text
install the graphical HixDownloader app from https://github.com/hixgame-dev/HixDownloader on this computer. detect the native operating system and cpu architecture, run agent/install-gui.py --plan, then install the matching package and any missing prerequisites from the README. leave any existing HixDownloader desktop installation unchanged.
```

With Python 3.11+, `python3 agent/install-gui.py` (or `py -3 agent/install-gui.py` in Windows PowerShell) validates the GitHub asset hash, then extracts to a versioned per-user folder without replacing an earlier app.

## Install with your agent

The standalone CLI and MCP support 64-bit Windows, Linux, and both Intel and Apple Silicon Macs. Copy this prompt into Codex or Hermes:

```text
install hixdownloader from https://github.com/hixgame-dev/HixDownloader for this agent. detect the operating system and cpu architecture in the environment where you run. read agent/MCP.md and run agent/install.py with the correct python launcher and client. use --plan to identify missing dependencies, install what is permitted, then verify download_video and prepare_video. leave any existing desktop app unchanged.
```

With the skill enabled, ask the agent to watch a YouTube video or listen to a track. It tries direct inspection first, then uses an authorized local download if needed. Results depend on the client's video, audio, and vision tools. See the [MCP setup guide](agent/MCP.md) and [standalone CLI guide](agent/README.md).

## Run or build the desktop app from source

Use Python 3.12+ with Tk. On Debian/Ubuntu, install the operating system's Tk bindings (usually `python3-tk`). Run `python HixDownloader.py` from the repository root.

Build separately on each native target:

```sh
python -m pip install --prefer-binary -r requirements-build.txt
python make_icon.py
# macOS only:
iconutil -c icns assets/HixDownloader.iconset -o assets/HixDownloader.icns
python -m PyInstaller --noconfirm HixDownloader.spec
```

Run only the appropriate lines for your operating system; `iconutil` is unnecessary on Windows and Linux. Build results are under `dist`. The [desktop workflow](.github/workflows/desktop.yml) documents the native packaging and smoke tests.

HixDownloader is licensed under the [MIT License](LICENSE). External tools use their own licenses.
