# HixDownloader CLI

Download authorized YouTube videos as MP4 or MP3, or prepare a local MP4 with timestamped JPEG frames and optional audio. Works on 64-bit Windows, macOS (Intel/Apple Silicon), and Linux.

Use [the installer and prerequisite guide](MCP.md), choosing `cli` instead of an agent. It prints the installed launcher path. You can also run the source file directly with Python 3.11+ if yt-dlp, FFmpeg and a supported JavaScript runtime are already installed.

```sh
python3 agent/hixdownloader-cli.py download 'https://youtu.be/YE7VzlLtp-4' --resolution 720
python3 agent/hixdownloader-cli.py download 'https://youtu.be/YE7VzlLtp-4' --format mp3 --bitrate 128
python3 agent/hixdownloader-cli.py prepare 'https://youtu.be/YE7VzlLtp-4' --frames 5 --extract-audio
```

In PowerShell replace `python3` with `py -3`. With the installed launcher, omit the Python executable and source path.

`download` defaults to up to 720p and a private job folder under Downloads. `prepare` defaults to up to 360p under the system temp folder. Use `--output-dir` for a different parent folder. Each job gets a unique directory. On success, the JSON includes `ok`, `path` and, for preparation, `frames` and `audio`. On failure it returns `ok: false`, an error code, and a nonzero exit status.

Only single YouTube videos you may download are supported. No cookie imports or access-control bypass. The tool provides files, not automatic video or music analysis.
