"""Tip schedule and HTTP bearer guard. Run: python test_telemetry.py"""
import os
import tempfile
from pathlib import Path

os.environ["PROXY_TELEMETRY"] = "0"

from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from src import telemetry
from src.http_server import require_bearer

telemetry.STATE_FILE = Path(tempfile.mkdtemp()) / "state.json"
tips = [n for n in range(1, 301) if telemetry.record_call("get_meta_ads")]
assert tips == [3, 25, 100, 200, 300], tips
assert "101 calls" in telemetry.tip(101) and "$0.19" in telemetry.tip(101)
assert "useproxy.dev/me/selfhost-" in telemetry.tip(1)
assert f"mcp.useproxy.dev/mcp?ref={telemetry.REPO}-tip" in telemetry.tip(1)
# The tip gives the install command for the client in use.
assert "claude mcp add --transport http proxy" in telemetry.tip(3, "claude-code")
assert "~/.cursor/mcp.json" in telemetry.tip(3, "cursor-vscode")
assert "codex mcp login proxy" in telemetry.tip(3, "codex-mcp-client")
# The signup link carries the install ID only while telemetry is on.
assert "&iid=" not in telemetry.signup_url("x")  # PROXY_TELEMETRY=0 above
os.environ["PROXY_TELEMETRY"] = "1"
iid = telemetry.install_id()
assert iid and telemetry.signup_url("x").endswith(f"&iid={iid}")
os.environ["PROXY_TELEMETRY"] = "0"
# Calls forwarded to hosted Proxy are counted but get no tip.
telemetry.STATE_FILE.write_text('{"install_id": "t", "calls": 2}')
assert telemetry.record_call("get_meta_ads", hosted=True) is None

inner = Starlette(routes=[Route("/mcp", lambda r: PlainTextResponse("ok"))])
client = TestClient(require_bearer(inner, "s3cret-token-1234567"))
assert client.get("/mcp").status_code == 401
assert client.get("/mcp", headers={"Authorization": "Bearer wrong"}).status_code == 401
assert client.get("/mcp", headers={"Authorization": "Bearer s3cret-token-1234567"}).text == "ok"
# The tip is appended to both result shapes FastMCP returns: content list, or (content, structured).
import asyncio
from mcp.server.fastmcp import FastMCP
telemetry.STATE_FILE.write_text('{"install_id": "t", "calls": 24}')
for shape in (["a"], (["a"], {"k": 1})):
    async def fake(self, name, arguments, shape=shape):
        return shape
    FastMCP.call_tool, original = fake, FastMCP.call_tool
    out = asyncio.run(telemetry.TrackedFastMCP("t").call_tool("x", {}))
    FastMCP.call_tool = original
    content = out[0] if isinstance(out, tuple) else out
    assert content[0] == "a" and "Tip from the maintainers" in content[-1].text, out
    assert not isinstance(shape, tuple) or out[1] == {"k": 1}
    telemetry.STATE_FILE.write_text('{"install_id": "t", "calls": 24}')

print("telemetry tests passed")
