#!/usr/bin/env python3
"""Local-only HixDownloader MCP tools. The downloader remains the CLI."""
import asyncio
import json
import os
from pathlib import Path
import signal
import sys
import subprocess
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations
from pydantic import Field

CLI = Path(__file__).resolve().with_name("hixdownloader-cli.py")
APPROVAL = Annotated[bool, Field(description="True only if the user requested or authorized a download and is allowed to download the video.")]
VIDEO_URL = Annotated[str, Field(max_length=2048, description="One HTTPS YouTube video URL. Preserve the video ID's case.")]
RESOLUTION = Literal[360, 480, 720, 1080, 1440, 2160]
WRITE_TOOL = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True)

server = MCPServer("hixdownloader", version="1.0.0", instructions=(
    "Download only with user authorization. Understand the user's intent in any language and case. "
    "Try direct playback or inspection with your available tools first. If you cannot inspect the requested "
    "media directly, use prepare_video for video or download_video with MP3 for music, only when a local "
    "download is authorized. A returned path is not proof you watched or listened."
))
active: set[asyncio.subprocess.Process] = set()
lock = asyncio.Lock()


def failure(code: str, message: str) -> dict:
    return {"ok": False, "error": code, "message": message}


def interrupt(proc: asyncio.subprocess.Process) -> None:
    if proc.returncode is None:
        try:
            if os.name == "nt":
                helper = Path(os.getenv("SystemRoot", r"C:\Windows")) / "System32/taskkill.exe"
                try:
                    subprocess.run([str(helper), "/PID", str(proc.pid), "/T", "/F"],
                                   timeout=5, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                finally:
                    if proc.returncode is None:
                        proc.kill()
            else:
                # The CLI handles SIGINT and cleans up its active downloader process group.
                proc.send_signal(signal.SIGINT)
        except (ProcessLookupError, OSError, subprocess.TimeoutExpired):
            pass


def terminate(_signum, _frame):
    for proc in tuple(active):
        interrupt(proc)
    raise SystemExit(0)


async def invoke(action: str, url: str, args: list[str], permitted: bool) -> dict:
    if not permitted:
        return failure("authorization_required", "Ask the user before downloading this video.")
    if lock.locked():
        return failure("busy", "Another HixDownloader request in this session is still running.")
    if not CLI.is_file():
        return failure("missing_cli", "Reinstall HixDownloader MCP from its repository.")
    async with lock:
        keys = ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT", "SystemRoot",
                "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA", "ProgramFiles", "PATHEXT", "XDG_CONFIG_HOME")
        env = {key: os.environ[key] for key in keys if key in os.environ}
        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable, str(CLI), action, "--timeout", "105", *args, "--", url,
                stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL, env=env, **({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
                            else {"start_new_session": True}),
            )
        except OSError:
            return failure("local_io_error", "Unable to start the installed HixDownloader CLI.")
        active.add(proc)
        try:
            data, _ = await asyncio.wait_for(proc.communicate(), timeout=150)
            try:
                result = json.loads(data)
            except (ValueError, UnicodeError):
                return failure("invalid_cli_result", "The installed CLI did not return a readable result.")
            if not isinstance(result, dict) or not isinstance(result.get("ok"), bool) or (
                result["ok"] and proc.returncode != 0
            ):
                return failure("invalid_cli_result", "The installed CLI returned an unexpected result.")
            return result
        except asyncio.TimeoutError:
            return failure("timeout", "HixDownloader took too long; try a lower resolution or fewer frames.")
        finally:
            if proc.returncode is None:
                interrupt(proc)
            active.discard(proc)


@server.tool(annotations=WRITE_TOOL)
async def download_video(
    url: VIDEO_URL, authorized: APPROVAL, format: Literal["mp4", "mp3"] = "mp4",
    resolution: RESOLUTION = 720, bitrate: Literal[128, 192, 256, 320] = 192,
) -> dict:
    """Download an authorized YouTube video to a new folder under Downloads; return the local media path."""
    return await invoke("download", url, [
        "--format", format, "--resolution", str(resolution), "--bitrate", str(bitrate),
    ], authorized)


@server.tool(annotations=WRITE_TOOL)
async def prepare_video(
    url: VIDEO_URL, authorized: APPROVAL, resolution: RESOLUTION = 360,
    frames: Annotated[int, Field(ge=1, le=8)] = 5, extract_audio: bool = False,
) -> dict:
    """If direct inspection is unavailable, prepare an authorized local MP4, timestamped frames and optional audio."""
    args = ["--resolution", str(resolution), "--frames", str(frames)]
    if extract_audio:
        args.append("--extract-audio")
    return await invoke("prepare", url, args, authorized)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, terminate)
    server.run(transport="stdio")
