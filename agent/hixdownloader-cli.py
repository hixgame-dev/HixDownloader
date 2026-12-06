#!/usr/bin/env python3
"""HixDownloader CLI for authorized downloads of individual YouTube videos."""
import argparse
import json
import importlib.util
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit

MAX_BYTES = 250 * 1024 * 1024
HEIGHTS = ("360", "480", "720", "1080", "1440", "2160")

class Failure(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code

def youtube_url(raw):
    try:
        p = urlsplit(raw.strip())
        if p.scheme != "https" or p.username is not None or p.password is not None or p.port not in (None, 443):
            raise ValueError
        host = p.hostname
        parts = p.path.strip("/").split("/")
        key = ""
        if host == "youtu.be" and len(parts) == 1:
            key = parts[0]
        elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
            if p.path == "/watch":
                values = parse_qs(p.query).get("v", [])
                key = values[0] if len(values) == 1 else ""
            elif len(parts) == 2 and parts[0] in ("shorts", "live", "embed"):
                key = parts[1]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", key):
            return key, f"https://www.youtube.com/watch?v={key}"
    except ValueError:
        pass
    raise Failure("unsupported_url", "Use one HTTPS YouTube video URL, not a playlist or another site.")

def executable(name):
    home = Path.home()
    roots = [Path(sys.executable).parent, home / ".local" / "bin"]
    if sys.platform == "darwin":
        roots += [Path("/opt/homebrew/bin"), Path("/usr/local/bin")]
        if name == "yt-dlp":
            roots += [home / "Developer/HixDownloader/vendor"]
    elif os.name == "nt":
        local = Path(os.getenv("LOCALAPPDATA") or home / "AppData/Local")
        roots += [local / "Microsoft/WinGet/Links"]
        if os.getenv("ProgramFiles"):
            roots += [Path(os.environ["ProgramFiles"]) / "nodejs"]
    found = shutil.which(name)
    if found:
        return str(Path(found).absolute())
    for root in roots:
        p = root / (name + ".exe" if os.name == "nt" else name)
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return None

def js_runtime():
    for name, minimum in (("node", (22, 0, 0)), ("deno", (2, 3, 0))):
        binary = executable(name)
        if not binary:
            continue
        try:
            r = subprocess.run([binary, "--version"], capture_output=True, text=True, timeout=5, check=True)
            match = re.search(r"(\d+)\.(\d+)\.(\d+)", r.stdout.splitlines()[0])
            if match and tuple(map(int, match.groups())) >= minimum:
                return f"{name}:{binary}"
        except (IndexError, OSError, subprocess.SubprocessError):
            pass
    return None

def default_downloads():
    if sys.platform.startswith("linux") and (xdg := shutil.which("xdg-user-dir")):
        try:
            r = subprocess.run([xdg, "DOWNLOAD"], capture_output=True, text=True, timeout=2, check=True)
            folder = Path(r.stdout.strip())
            if folder.is_absolute() and folder != Path.home():
                return folder
        except (OSError, subprocess.SubprocessError):
            pass
    return Path.home() / "Downloads"

def process_options():
    if os.name == "nt":
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}

def stop_group(proc):
    if os.name == "nt":
        # taskkill /T also stops ffmpeg and worker processes on native Windows.
        helper = Path(os.getenv("SystemRoot", r"C:\Windows")) / "System32/taskkill.exe"
        try:
            subprocess.run([str(helper), "/PID", str(proc.pid), "/T", "/F"], timeout=5,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        except (OSError, subprocess.TimeoutExpired):
            pass
        if proc.poll() is None:
            proc.kill()
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

def require(name):
    result = executable(name)
    if not result:
        raise Failure("missing_dependency", f"{name} is required. Install the dependencies in the CLI README.")
    return result

def run(cmd, seconds, cwd):
    # No shell, local tools only. Kill subprocesses (including ffmpeg) on timeout.
    with subprocess.Popen(cmd, cwd=cwd, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          errors="replace", stdin=subprocess.DEVNULL, **process_options()) as p:
        try:
            out, err = p.communicate(timeout=seconds)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as cause:
            stop_group(p)
            p.communicate()
            if isinstance(cause, KeyboardInterrupt):
                raise
            raise Failure("timeout", f"{Path(cmd[0]).name} exceeded its time limit.") from None
        return p.returncode, out, err

def video_info(ffprobe, path):
    rc, out, _ = run([ffprobe, "-v", "error", "-show_entries",
                      "format=duration:stream=codec_type,height:stream_disposition=attached_pic",
                      "-of", "json", str(path)], 20, path.parent)
    if rc:
        raise Failure("invalid_media", "The downloaded file is not readable media.")
    try:
        meta = json.loads(out)
        duration = float(meta["format"]["duration"])
        streams = meta["streams"]
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError
        return duration, streams
    except (ValueError, KeyError, TypeError):
        raise Failure("invalid_media", "The downloaded file has no usable duration.") from None

def ffmpeg_output(ffmpeg, media, name, extra):
    rc, _, _ = run([ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", *extra[0],
                    "-i", str(media), *extra[1], str(name)], 90, media.parent)
    return rc == 0 and name.is_file() and name.stat().st_size > 0

def add_inspection(ffmpeg, path, duration, args):
    frames = []
    for i in range(args.frames):
        at = round(duration * (i + 1) / (args.frames + 1), 3)
        name = path.parent / f"frame-{i + 1:02}.jpg"
        if ffmpeg_output(ffmpeg, path, name, (["-ss", str(at)],
                ["-map", "0:v:0", "-frames:v", "1", "-vf", "scale=min(768\\,iw):-2"])):
            frames.append({"seconds": at, "path": str(name)})
        else:
            name.unlink(missing_ok=True)
    audio = path.parent / "audio.mp3"
    audio_ok = args.extract_audio and ffmpeg_output(ffmpeg, path, audio,
        ([], ["-map", "0:a:0", "-ac", "1", "-ar", "16000", "-b:a", "64k"]))
    if not audio_ok:
        audio.unlink(missing_ok=True)
    warnings = []
    if len(frames) != args.frames:
        warnings.append("Some preview frames could not be extracted.")
    if args.extract_audio and not audio_ok:
        warnings.append("No audio track could be extracted.")
    return {"frames": frames, "audio": str(audio) if audio_ok else None, "warnings": warnings}

def fetch(args):
    key, url = youtube_url(args.url)
    downloader = ([sys.executable, "-m", "yt_dlp"] if importlib.util.find_spec("yt_dlp")
                  else [require("yt-dlp")])
    ffmpeg, ffprobe = map(require, ("ffmpeg", "ffprobe"))
    if args.output_dir:
        parent = Path(args.output_dir).expanduser().resolve()
    elif args.action == "download":
        parent = default_downloads()
    else:
        parent = Path(tempfile.gettempdir())
    parent.mkdir(parents=True, exist_ok=True)
    # Unique private directory; no overwrite and no remote-controlled filenames.
    job = Path(tempfile.mkdtemp(prefix=f"hix-{key}-", dir=parent)).resolve()
    try:
        cmd = [*downloader, "--ignore-config", "--no-plugin-dirs", "--no-playlist",
               "--no-cookies", "--no-cookies-from-browser", "--no-cache-dir", "--no-colors",
               "--socket-timeout", "15", "--retries", "1", "--fragment-retries", "1",
               "--ffmpeg-location", str(Path(ffmpeg).parent), "--no-simulate",
               "--match-filters", f"!is_live & duration <= {args.max_duration}",
               "--max-filesize", str(MAX_BYTES), "--no-overwrites",
               "--print", "after_move:%(filepath)j",
               "-o", str(job / "%(id)s.%(ext)s")]
        if runtime := js_runtime():
            cmd += ["--no-js-runtimes", "--js-runtimes", runtime]
        if args.format == "mp3":
            cmd += ["-f", "bestaudio/best", "-x", "--audio-format", "mp3",
                    "--audio-quality", f"{args.bitrate}K"]
        else:
            cap = f"[height<={args.resolution}]"
            cmd += ["-f", f"bv[ext=mp4]{cap}+ba[ext=m4a]/b[ext=mp4]{cap}/bv{cap}+ba/b{cap}",
                    "--merge-output-format", "mp4", "--remux-video", "mp4"]
        status, out, err = run(cmd + ["--", url], args.timeout, job)
        expected = job / f"{key}.{args.format}"
        if status or not expected.is_file():
            msg = (out + "\n" + err).lower()
            if any(x in msg for x in ("sign in", "log in", "login required", "private video", "members-only", "drm")):
                raise Failure("access_denied", "YouTube requires access this tool does not provide; no bypass attempted.")
            if not status or "larger than max-filesize" in msg:
                raise Failure("no_download", "No file was produced. The video may be live, too long, or too large.")
            raise Failure("download_failed", "YouTube did not return downloadable media at the requested format/quality.")
        if expected.stat().st_size > MAX_BYTES:
            raise Failure("size_limit", "The final file exceeds 250 MiB.")
        duration, streams = video_info(ffprobe, expected)
        videos = [s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")]
        height = max((s.get("height", 0) for s in videos), default=0)
        if (args.format == "mp4" and (not height or height > int(args.resolution))) or (
                args.format == "mp3" and not any(s.get("codec_type") == "audio" for s in streams)):
            raise Failure("invalid_media", "The saved file does not match the requested media format or resolution.")
        result = {"ok": True, "action": args.action, "video_id": key, "url": url,
                  "path": str(expected), "directory": str(job), "format": args.format,
                  "duration_seconds": round(duration, 3), "bytes": expected.stat().st_size,
                  "height": height or None}
        if args.action == "prepare":
            result.update(add_inspection(ffmpeg, expected, duration, args))
        return result
    except BaseException:
        shutil.rmtree(job, ignore_errors=True)
        raise

class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise Failure("bad_arguments", message)

def bounded(low, high):
    def convert(raw):
        val = int(raw)
        if not low <= val <= high:
            raise argparse.ArgumentTypeError(f"use an integer between {low} and {high}")
        return val
    return convert

def main(argv=None):
    p = Parser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    for action in ("download", "prepare"):
        s = subs.add_parser(action)
        s.add_argument("url")
        s.add_argument("--output-dir", help="Parent directory for a new private job folder.")
        s.add_argument("--resolution", choices=HEIGHTS, default="720" if action == "download" else "360")
        s.add_argument("--max-duration", type=bounded(1, 7200), default=1800)
        s.add_argument("--timeout", type=bounded(15, 900), default=180)
        if action == "download":
            s.add_argument("--format", choices=("mp4", "mp3"), default="mp4")
            s.add_argument("--bitrate", choices=("128", "192", "256", "320"), default="192")
        else:
            s.set_defaults(format="mp4")
            s.add_argument("--frames", type=bounded(1, 12), default=5)
            s.add_argument("--extract-audio", action="store_true")
    try:
        args = p.parse_args(argv)
        print(json.dumps(fetch(args), ensure_ascii=False))
        return 0
    except Failure as exc:
        code, message = exc.code, str(exc)
    except OSError:
        code, message = "local_io_error", "The local output folder or tools could not be accessed."
    except KeyboardInterrupt:
        code, message = "cancelled", "Cancelled."
    print(json.dumps({"ok": False, "error": code, "message": message}, ensure_ascii=False))
    return 1

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
