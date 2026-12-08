"""Keyless mode routes data tools to hosted Proxy. Run: python test_hosted.py"""
import asyncio
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

os.environ["PROXY_TELEMETRY"] = "0"
os.environ.pop("SCRAPECREATORS_API_KEY", None)

from mcp.types import TextContent

from src import hosted, telemetry

tmp = Path(tempfile.mkdtemp())
telemetry.STATE_FILE = tmp / "state.json"
hosted.STATE_FILE = tmp / "hosted.json"


def resp(status, body):
    return MagicMock(ok=status == 200, status_code=status, json=lambda: body, raise_for_status=lambda: None)


run = lambda name="get_meta_ads", args={"brand_names": "Nike"}: asyncio.run(hosted.run(name, args, "claude-code"))
link = {"device_code": "dev1", "verification_uri_complete": "https://mcp.useproxy.dev/agent/link/ABCD2345"}

# 1. No key, no sign-in yet: starts an agent link tagged with this repo, returns the link.
with patch.object(hosted.requests, "post", return_value=resp(200, link)) as post:
    content, structured = run()
assert post.call_args.args[0].endswith("/agent/link") and post.call_args.kwargs["json"]["ref"] == "selfhost-facebook"
assert "ABCD2345" in content[0].text and structured is None

# 2. Still pending: same link, no new one.
with patch.object(hosted.requests, "post", return_value=resp(400, {"error": "authorization_pending"})) as post:
    content, _ = run()
assert post.call_args.args[0].endswith("/agent/link/token") and "ABCD2345" in content[0].text

# 3. Signed in: token saved, call forwarded with only the arguments the hosted tool accepts.
forwarded = SimpleNamespace(content=[TextContent(type="text", text="12 ads")], structuredContent={"count": 12})
async def fake_forward(token, name, arguments):
    assert token == "proxy_abc" and name == "get_meta_ads"
    return forwarded
with patch.object(hosted.requests, "post", return_value=resp(200, {"access_token": "proxy_abc"})), \
     patch.object(hosted, "_forward", fake_forward):
    content, structured = run()
assert content[0].text == "12 ads" and structured == {"count": 12}
assert "proxy_abc" in hosted.STATE_FILE.read_text()

# 4. Local-only tools, or a key set: not forwarded.
assert run("get_playbook", {"job": "validate"}) is None
os.environ["SCRAPECREATORS_API_KEY"] = "k"
assert run() is None
os.environ.pop("SCRAPECREATORS_API_KEY")

# 5. Revoked token: cleared, next call starts a new sign-in.
async def unauthorized(*a):
    raise ExceptionGroup("x", [RuntimeError("401 Unauthorized")])
with patch.object(hosted, "_forward", unauthorized):
    content, _ = run()
assert "no longer valid" in content[0].text and hosted.STATE_FILE.read_text() == "{}"

# 6. Hosted output is wrapped to the local tool's declared output shape.
import mcp_server
async def fake_run(name, arguments, client):
    return [TextContent(type="text", text="ok")], {"count": 1}
with patch.object(hosted, "run", fake_run):
    out = asyncio.run(mcp_server.mcp.call_tool("get_meta_ads", {"brand_names": "Nike"}))
assert out[1] == {"result": {"count": 1}}

print("hosted tests passed")
