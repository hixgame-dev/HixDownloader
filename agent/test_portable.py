"""Offline smoke checks for the CLI and the actual stdio MCP transport."""
import asyncio
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from mcp import Client, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).resolve().parent
CLI = HERE / "hixdownloader-cli.py"
MCP = HERE / "hixdownloader-mcp.py"
INSTALL = HERE / "install.py"


def check_cli():
    with tempfile.TemporaryDirectory(prefix="hix smoke ü ") as tmp:
        r = subprocess.run([sys.executable, str(CLI), "download", "https://example.com/video",
                            "--output-dir", tmp], capture_output=True, encoding="utf-8")
        assert r.returncode == 1 and json.loads(r.stdout)["error"] == "unsupported_url", r
        assert not list(Path(tmp).iterdir())
    plan = json.loads(subprocess.check_output([sys.executable, str(INSTALL), "both", "--plan"], encoding="utf-8"))
    assert plan["os"] == platform.system(), plan
    assert plan["architecture"] in ("x86_64", "arm64"), plan
    assert plan["clients"] == ["codex", "hermes"], plan
    print("CLI and platform installer plan:", plan["os"], plan["architecture"])


async def check_mcp():
    params = StdioServerParameters(command=sys.executable, args=[str(MCP)])
    async with Client(stdio_client(params)) as client:
        tools = (await client.list_tools()).tools
        assert {t.name for t in tools} == {"download_video", "prepare_video"}
        denied = await client.call_tool("download_video", {
            "url": "https://youtu.be/YE7VzlLtp-4", "authorized": False, "format": "mp3",
        })
        assert "authorization_required" in denied.model_dump_json(), denied
        bad_url = await client.call_tool("prepare_video", {
            "url": "https://example.com/video", "authorized": True,
        })
        assert "unsupported_url" in bad_url.model_dump_json(), bad_url
    print("MCP tools and CLI subprocess response verified")


if __name__ == "__main__":
    check_cli()
    asyncio.run(check_mcp())
