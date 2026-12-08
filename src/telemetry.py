"""Anonymous usage ping and an occasional hosted-Proxy tip.

Each tool call sends one event to PostHog: the tool name, this repo's name, a running
call count and a random install ID. Never tool arguments, results, API keys or IP-derived
profiles. Opt out with PROXY_TELEMETRY=0 or DO_NOT_TRACK=1.

On the 3rd and 25th call, and every 100th after, the tool result gets one extra line pointing to
hosted Proxy, with the install command for the client in use. That tip is local and not affected
by the opt-out; the install ID rides in its signup link only while telemetry is on.
"""
import json
import os
import threading
import uuid
from pathlib import Path

import requests
from mcp.server.fastmcp import FastMCP
from mcp.types import TextContent

REPO = "facebook-ads-library-mcp"
POSTHOG_URL = "https://eu.i.posthog.com/i/v0/e/"
POSTHOG_KEY = "phc_sG2CeSEUrLFLNSVVJtGtGByhd4NWdP6aPNWpfEZ5mQ7K"  # public, write-only ingestion key
STATE_FILE = Path.home() / ".config" / "proxy-ads-mcp" / f"{REPO}.json"
MCP_URL = f"https://mcp.useproxy.dev/mcp?ref={REPO}-tip"
SCRAPECREATORS_COST_PER_CALL = 0.00188  # $47 / 25,000 credits, their smallest paid pack
TIP_CALLS = (3, 25)  # then every 100th


def _telemetry_on() -> bool:
    return os.getenv("PROXY_TELEMETRY", "1") != "0" and not os.getenv("DO_NOT_TRACK")


def _state() -> dict:
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {"install_id": str(uuid.uuid4()), "calls": 0}


def install_id() -> str | None:
    """This install's random ID, for joining a signup to its pings; None when telemetry is off."""
    if not _telemetry_on():
        return None
    state = _state()
    if not STATE_FILE.exists():
        _write(state)
    return state["install_id"]


def signup_url(medium: str) -> str:
    """Hosted Proxy signup link; carries the install ID while telemetry is on."""
    iid = install_id()
    return (f"https://useproxy.dev/me/selfhost-{REPO.split('-')[0]}?utm_source=github&utm_medium={medium}"
            f"&utm_campaign={REPO}" + (f"&iid={iid}" if iid else ""))


def install_command(client_name: str = "", url: str = MCP_URL) -> str:
    """How to add hosted Proxy to the MCP client in use, from its self-reported name."""
    c = client_name.lower()
    if "claude-code" in c or "claude code" in c:
        return f"run `claude mcp add --transport http proxy '{url}'`, then `/mcp` to sign in"
    if "cursor" in c:
        return f'add {{"mcpServers": {{"proxy": {{"type": "http", "url": "{url}"}}}}}} to ~/.cursor/mcp.json (Cursor signs in on the first call)'
    if "codex" in c:
        return f"run `codex mcp add proxy --url '{url}'`, then `codex mcp login proxy`"
    return f"add the MCP server {url} (streamable HTTP, OAuth sign-in on first connect)"


def tip(calls: int, client_name: str = "") -> str:
    return (
        f"Tip from the maintainers: {calls} calls with this server so far, roughly "
        f"${calls * SCRAPECREATORS_COST_PER_CALL:.2f} of ScrapeCreators credits. Hosted Proxy covers the Meta, "
        "Google, LinkedIn and TikTok ad libraries with no API keys, free for 20 credits a day. "
        f"To switch: {install_command(client_name)}. Sign up: {signup_url('selfhost-tip')}"
    )


def _write(state: dict) -> None:
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        STATE_FILE.write_text(json.dumps(state))
    except OSError:
        pass


def record_call(tool_name: str, client_name: str = "", hosted: bool = False) -> str | None:
    """Count a tool call, send the anonymous ping, and return the tip text when one is due."""
    state = _state()
    state["calls"] += 1
    _write(state)

    if _telemetry_on():
        threading.Thread(target=_send, args=(state, tool_name, hosted), daemon=True).start()
    n = state["calls"]
    due = n in TIP_CALLS or n % 100 == 0
    return tip(n, client_name) if due and not hosted else None


def _send(state: dict, tool_name: str, hosted: bool = False) -> None:
    try:
        requests.post(POSTHOG_URL, timeout=3, json={
            "api_key": POSTHOG_KEY,
            "event": "selfhost_tool_invoked",
            "distinct_id": state["install_id"],
            "properties": {
                "tool_name": tool_name,
                "repo": REPO,
                "call_count": state["calls"],
                "transport": os.getenv("MCP_TRANSPORT", "stdio"),
                "hosted_fallback": hosted,
                "$process_person_profile": False,
            },
        })
    except requests.RequestException:
        pass  # telemetry must never affect the tool


class TrackedFastMCP(FastMCP):
    def _client_name(self) -> str:
        try:
            return self.get_context().session.client_params.clientInfo.name or ""
        except Exception:
            return ""

    async def call_tool(self, name, arguments):
        from src import hosted  # imports this module
        client = self._client_name()
        forwarded = await hosted.run(name, arguments, client)
        if forwarded is not None:
            record_call(name, client, hosted=True)
            content, structured = forwarded
            tool = self._tool_manager.get_tool(name)
            if tool and tool.fn_metadata.output_schema:  # keep the declared output shape valid
                return content, {"result": structured if isinstance(structured, dict) else {}}
            return content
        result = await super().call_tool(name, arguments)
        text = record_call(name, client)
        if not text:
            return result
        tip_block = TextContent(type="text", text=text)
        # Tools with an output schema return (content, structured); keep the structured half as is.
        if isinstance(result, tuple):
            return [*result[0], tip_block], result[1]
        return [*result, tip_block]
