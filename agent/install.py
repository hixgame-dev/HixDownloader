#!/usr/bin/env python3
"""Install HixDownloader CLI and optional local MCP for this Python's host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import runpy
import shlex
import shutil
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent
CLIENTS = ("codex", "hermes")
NAME = "hixdownloader"


def die(message):
    raise SystemExit(message)


def host():
    system = platform.system()
    raw = platform.machine().lower()
    arch = {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(raw, raw)
    if system not in ("Darwin", "Windows", "Linux") or arch not in ("x86_64", "arm64") or sys.maxsize <= 2**32:
        die(f"Unsupported setup: {system} {raw}. Use 64-bit Python on macOS, Windows or Linux.")
    return system, arch


def target(system):
    home = Path.home()
    if system == "Windows":
        return Path(os.getenv("LOCALAPPDATA") or home / "AppData/Local") / "HixDownloader" / "agent"
    return home / ".local/share/hixdownloader-mcp"


def dependency_plan(system, missing):
    if not missing:
        return []
    if system == "Darwin" and shutil.which("brew"):
        return [["brew", "install", *missing]]
    if system == "Windows" and shutil.which("winget"):
        ids = {"ffmpeg": "Gyan.FFmpeg", "node": "OpenJS.NodeJS.LTS"}
        return [["winget", "install", "--exact", "--id", ids[item]] for item in missing]
    if system == "Linux":
        for cmd, verb in (("apt-get", "install"), ("dnf", "install"), ("pacman", "-S"), ("zypper", "install")):
            if shutil.which(cmd):
                packages = ["nodejs" if pkg == "node" else pkg for pkg in missing]
                return [[cmd, verb, *packages]]
    return []


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".new")
    with temp.open("xb") as stream:
        stream.write(data)
    temp.replace(path)


def hash_bytes(data):
    return hashlib.sha256(data).hexdigest()


def install_skill(client):
    home = Path.home()
    if client == "codex":
        root = Path(os.getenv("CODEX_HOME") or home / ".codex") / "skills"
    else:
        root = Path(os.getenv("HERMES_HOME") or home / ".hermes") / "skills/media"
    path = root / NAME / "SKILL.md"
    marker = path.with_name(".hixdownloader-skill.sha256")
    data = (SOURCE / "SKILL.md").read_bytes()
    if path.is_file() and path.read_bytes() != data:
        previous = marker.read_text().strip() if marker.is_file() else None
        if previous != hash_bytes(path.read_bytes()):
            print(f"Kept existing, unmanaged skill: {path}. Review agent/SKILL.md before replacing it.")
            return
    if not path.exists() or path.read_bytes() != data:
        write(path, data)
    write(marker, hash_bytes(data).encode())


def run(cmd, **kwargs):
    return subprocess.run([str(x) for x in cmd], check=True, **kwargs)


def register(client, exe, entry):
    cli = shutil.which(client)
    if not cli:
        die(f"{client} is not on PATH in this environment. Install/start its local CLI first.")
    if client == "codex":
        rows = json.loads(run([cli, "mcp", "list", "--json"], capture_output=True, text=True).stdout)
        existing = next((row for row in rows if row.get("name") == NAME), None)
        if existing is not None:
            transport = existing.get("transport", {})
            if transport.get("command") != str(exe) or transport.get("args") != [str(entry)]:
                die("A different HixDownloader MCP entry exists in Codex; left it unchanged.")
            print("Kept existing Codex MCP registration.")
        else:
            run([cli, "mcp", "add", NAME, "--", exe, entry])
    else:
        listing = run([cli, "mcp", "list"], capture_output=True, text=True, errors="replace").stdout
        listing = re.sub(r"\x1b\[[0-9;]*m", "", listing)
        if not re.search(r"(?m)^\s*hixdownloader\s+", listing):
            # Versions with interactive discovery ask to enable the two tools.
            run([cli, "mcp", "add", NAME, "--command", exe, "--args", entry], input="y\n", text=True)
        else:
            print("Kept existing Hermes MCP registration.")
        run([cli, "mcp", "test", NAME])
    install_skill(client)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("client", nargs="?", default="cli", choices=("cli", "codex", "hermes", "both"))
    p.add_argument("--plan", action="store_true", help="Print target OS, native architecture and missing prerequisites; make no changes")
    p.add_argument("--install-deps", action="store_true", help="Run the native package manager for missing FFmpeg/Node; never invokes sudo")
    a = p.parse_args()
    if sys.version_info < (3, 11):
        die("Python 3.11 or newer is required.")
    system, arch = host()
    dest = target(system)
    backend = runpy.run_path(str(SOURCE / "hixdownloader-cli.py"))
    which = backend["executable"]
    missing = []
    if not (which("ffmpeg") and which("ffprobe")):
        missing.append("ffmpeg")
    if not backend["js_runtime"]():
        missing.append("node")
    commands = dependency_plan(system, missing)
    clients = CLIENTS if a.client == "both" else (() if a.client == "cli" else (a.client,))
    if a.plan:
        print(json.dumps({"os": system, "architecture": arch, "install_dir": str(dest),
                          "clients": clients, "missing": missing, "package_commands": commands}))
        return
    not_found = [client for client in clients if not shutil.which(client)]
    if not_found:
        die("Install these agent CLIs in this same environment first: " + ", ".join(not_found))
    if missing and a.install_deps and commands:
        if system == "Linux" and os.geteuid() != 0:
            die("The system package manager needs admin approval. Use --plan for the missing package command.")
        for cmd in commands:
            run(cmd)
        missing = [pkg for pkg in missing if not (
            (which("ffmpeg") and which("ffprobe")) if pkg == "ffmpeg" else backend["js_runtime"]())]
    if missing:
        die("Missing " + ", ".join(missing) + ". Use --plan or the setup guide, then rerun in a fresh shell.")
    marker = dest / ".hixdownloader-mcp"
    if dest.is_symlink() or (dest.exists() and not marker.is_file()):
        die(f"Existing unrecognized folder left unchanged: {dest}")
    dest.mkdir(parents=True, exist_ok=True)
    marker.touch(exist_ok=True)
    if system == "Windows":
        exe = dest / "venv/Scripts/python.exe"
    else:
        exe = dest / "venv/bin/python"
    if not exe.is_file():
        run([sys.executable, "-m", "venv", dest / "venv"])
    # Prefer published wheels, including the latest compatible transitive wheels on Intel Mac.
    run([exe, "-m", "pip", "--disable-pip-version-check", "install", "--prefer-binary", "mcp==2.3.0", "yt-dlp[default]==2026.12.6"])
    for name in ("hixdownloader-cli.py", "hixdownloader-mcp.py"):
        write(dest / name, (SOURCE / name).read_bytes())
    # Store a CLI launcher alongside the portable environment; leave existing launchers alone.
    if system == "Windows":
        launcher = dest / "hixdownloader.cmd"
        data = b'@echo off\r\n"%~dp0venv\\Scripts\\python.exe" "%~dp0hixdownloader-cli.py" %*\r\n'
    else:
        launcher = dest / "hixdownloader"
        data = b'#!/bin/sh\nhere=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || exit\nexec "$here/venv/bin/python" "$here/hixdownloader-cli.py" "$@"\n'
    write(launcher, data)
    if system != "Windows":
        launcher.chmod(0o700)
    run([exe, dest / "hixdownloader-cli.py", "--help"], stdout=subprocess.DEVNULL)
    for client in clients:
        register(client, exe, dest / "hixdownloader-mcp.py")
    print(f"Installed {system} {arch}. CLI: {launcher}")
    if clients:
        print("Start a fresh agent session.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        die(f"Installation step did not finish: {exc}")
