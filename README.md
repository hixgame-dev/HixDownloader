# HixDownloader

An open-source YouTube downloader for Apple Silicon (M-series) Macs. Choose a maximum resolution for MP4 or a bitrate for MP3, pick an output folder, and save your preferred settings as a profile.

- [Download the Mac app](https://github.com/hixgame-dev/HixDownloader/releases/latest)
- Downloads run locally on your Mac. The app does not use a download server or read browser cookies.
- Profile settings stay on your Mac in `~/Library/Application Support/HixDownloader/settings.json`.
- Only download content you have permission to download.

## Install with your agent

The standalone CLI and MCP support Windows, Linux, and both Intel and Apple Silicon Macs. The graphical Mac app above remains Apple Silicon-only. Copy this prompt into Codex or Hermes:

```text
install hixdownloader from https://github.com/hixgame-dev/HixDownloader for this agent. detect the operating system and cpu architecture in the environment where you run. read agent/MCP.md and run agent/install.py with the correct python launcher and client. use --plan to identify missing dependencies, install what is permitted, then verify download_video and prepare_video. leave any existing desktop app unchanged.
```

With the skill enabled, ask your agent to watch a YouTube video or listen to a track. It tries direct inspection first and uses an authorized local download if needed. Results depend on the client's actual video, audio and vision tools. See the [MCP setup guide](agent/MCP.md) and [standalone CLI guide](agent/README.md).

## Run from source

Install the dependencies with [Homebrew](https://brew.sh/). Use an Apple Silicon build of [Python 3.14](https://www.python.org/downloads/macos/) with Tk support.

```sh
brew install yt-dlp ffmpeg node
python3.14 HixDownloader.py
```

## Build the macOS app

On an Apple Silicon Mac, run these commands from the repository directory:

```sh
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-build.txt
.venv/bin/python make_icon.py
iconutil -c icns assets/HixDownloader.iconset -o assets/HixDownloader.icns
.venv/bin/python -m PyInstaller --noconfirm HixDownloader.spec
```

The build creates `dist/HixDownloader.app`. The bundle does not include `yt-dlp`, FFmpeg, or Node.js. To run a quick UI check, use:

```sh
dist/HixDownloader.app/Contents/MacOS/HixDownloader --smoke /tmp/hixdownloader-smoke.txt
```

HixDownloader is licensed under the [MIT License](LICENSE). External tools use their own licenses.
