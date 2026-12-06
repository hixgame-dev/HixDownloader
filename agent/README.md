# HixDownloader CLI

Download an authorized YouTube video as MP4 or MP3, or prepare an MP4 with timestamped JPEG frames and optional audio when an agent can't play the YouTube page. Everything runs locally on the Mac.

## Install on macOS

From the root of this repository:

```sh
brew install python yt-dlp ffmpeg node
mkdir -p "$HOME/.local/bin"
install -m 755 agent/hixdownloader-cli.py "$HOME/.local/bin/hixdownloader"
```

## Use in Terminal

```sh
~/.local/bin/hixdownloader download 'https://youtu.be/YE7VzlLtp-4' --resolution 720
~/.local/bin/hixdownloader download 'https://youtu.be/YE7VzlLtp-4' --format mp3 --bitrate 128
~/.local/bin/hixdownloader prepare 'https://youtu.be/YE7VzlLtp-4' --frames 5 --extract-audio
```

`download` defaults to up to 720p in your Downloads folder. `prepare` defaults to up to 360p in a system temporary folder. Use `--output-dir` for a different parent folder. Each job gets its own directory and never overwrites an existing download. Delete the job folder when no longer needed.

The CLI returns one JSON object. A successful result has `ok: true` and the exact media `path`. Preparation also returns `frames` (image paths and timestamps) and `audio` (a path or null). Failure returns `ok: false`, an error code and message, and a nonzero exit status. See each command's `--help` for options.

## Connect Codex and Hermes

```sh
mkdir -p "$HOME/.codex/skills/hixdownloader" "$HOME/.hermes/skills/media/hixdownloader"
cp -n agent/SKILL.md "$HOME/.codex/skills/hixdownloader/SKILL.md"
cp -n agent/SKILL.md "$HOME/.hermes/skills/media/hixdownloader/SKILL.md"
```

Start a fresh agent session. Example: “Open this YouTube video. If playback fails, use HixDownloader to download and inspect a local copy. I have permission to download it.” The CLI prepares files; it does not transcribe speech or analyze the video itself.

Use only for content you may download. No cookie imports, playlist downloads, other sites or restriction bypass. The installed GUI app is separate and unchanged.
