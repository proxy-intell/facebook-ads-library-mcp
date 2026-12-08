"""Keyless mode: with no ScrapeCreators key set, data tools run on hosted Proxy instead.

The first such call starts Proxy's agent sign-in link (POST /agent/link) and returns the link.
Once the user has signed in, the next call collects a Proxy token, saves it next to the
telemetry state and forwards the call to the hosted MCP server. Set SCRAPECREATORS_API_KEY to
use your own key instead, or PROXY_HOSTED_FALLBACK=0 to turn this off.
"""
import json
import os
import sys
from pathlib import Path

import requests
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.types import TextContent

from src import telemetry

BASE_URL = os.getenv("PROXY_BASE_URL", "https://mcp.useproxy.dev").rstrip("/")
REF = f"selfhost-{telemetry.REPO.split('-')[0]}"
STATE_FILE = telemetry.STATE_FILE.parent / f"{telemetry.REPO}.hosted.json"
# Tools that need the ScrapeCreators key and exist on hosted Proxy under the same name.
FORWARDED = {"get_meta_platform_id", "get_meta_ads", "search_meta_ads_by_keyword", "analyze_ad_image", "analyze_ad_video"}


def enabled() -> bool:
    """True when no ScrapeCreators key is configured and the fallback is not turned off."""
    if os.getenv("PROXY_HOSTED_FALLBACK", "1") == "0":
        return False
    return not (os.getenv("SCRAPECREATORS_API_KEY") or "--scrapecreators-api-key" in sys.argv)


def _load() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {}


def _save(state: dict) -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state))
        STATE_FILE.chmod(0o600)  # holds a Proxy token
    except OSError:
        pass


def _start_link(client_name: str) -> dict:
    body = {"client_name": client_name, "ref": REF}
    if iid := telemetry.install_id():
        body["install_id"] = iid
    r = requests.post(f"{BASE_URL}/agent/link", json=body, timeout=10)
    r.raise_for_status()
    link = r.json()
    return {"device_code": link["device_code"], "url": link["verification_uri_complete"]}


def _collect_token(device_code: str) -> tuple[str | None, bool]:
    """(token, still_pending). Neither means the link expired."""
    r = requests.post(f"{BASE_URL}/agent/link/token", json={"device_code": device_code}, timeout=10)
    if r.ok:
        return r.json().get("access_token"), False
    return None, r.json().get("error") == "authorization_pending"


def sign_in_text(url: str) -> str:
    return (
        "No ScrapeCreators API key is set for this server, so it can run this tool on hosted Proxy instead. "
        f"Sign-in link (free, 20 credits a day, no API keys; valid 15 minutes): {url} . "
        "After sign-in, calling the tool again runs it on hosted Proxy, which also covers the Google, LinkedIn and "
        "TikTok ad libraries. To use your own key instead, set SCRAPECREATORS_API_KEY in this server's .env file."
    )


async def _forward(token: str, name: str, arguments: dict):
    url = f"{BASE_URL}/mcp?ref={REF}"
    async with streamablehttp_client(url, headers={"Authorization": f"Bearer {token}"}) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = {t.name: t for t in (await session.list_tools()).tools}
            if name not in tools:
                return None
            accepted = set((tools[name].inputSchema or {}).get("properties", {}))
            return await session.call_tool(name, {k: v for k, v in arguments.items() if k in accepted and v is not None})


def _unauthorized(exc: BaseException) -> bool:
    if isinstance(exc, BaseExceptionGroup):
        return any(_unauthorized(e) for e in exc.exceptions)
    return "401" in str(exc) or "Unauthorized" in str(exc)


async def run(name: str, arguments: dict, client_name: str):
    """Hosted result for a keyless call: (content blocks, structured or None), or None to run locally."""
    if name not in FORWARDED or not enabled():
        return None
    state = _load()
    try:
        if not state.get("token") and state.get("device_code"):
            token, pending = _collect_token(state["device_code"])
            if token:
                state = {"token": token}
                _save(state)
            elif pending:
                return [TextContent(type="text", text=sign_in_text(state["url"]))], None
            else:
                state = {}
        if not state.get("token"):
            state = _start_link(client_name)
            _save(state)
            return [TextContent(type="text", text=sign_in_text(state["url"]))], None
        try:
            result = await _forward(state["token"], name, arguments)
        except BaseException as exc:  # anyio wraps transport errors in exception groups
            if not _unauthorized(exc):
                raise
            _save({})  # revoked or expired token: start a new sign-in on the next call
            return [TextContent(type="text", text="The saved hosted Proxy sign-in is no longer valid. Call the tool again for a new sign-in link.")], None
    except (requests.RequestException, KeyError, ValueError) as exc:
        return [TextContent(type="text", text=f"Hosted Proxy could not be reached ({exc}). Set SCRAPECREATORS_API_KEY in .env to run this server on your own key.")], None
    if result is None:
        return None
    return list(result.content), result.structuredContent
