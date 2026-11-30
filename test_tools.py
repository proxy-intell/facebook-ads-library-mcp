"""Tool behaviour through a real MCP client session, with ScrapeCreators stubbed. Run: python test_tools.py"""
import asyncio
import base64
import json
import os
import re
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

os.environ["PROXY_TELEMETRY"] = "0"
os.environ["SCRAPECREATORS_API_KEY"] = "test"

import requests
from mcp.shared.memory import create_connected_server_and_client_session as connect

from src import ad_history, telemetry
from src.services import media_cache_service, scrapecreators_service

telemetry.STATE_FILE = Path(tempfile.mkdtemp()) / "state.json"
ad_history.HISTORY_FILE = Path(tempfile.mkdtemp()) / "history.json"
media_cache_service.image_cache.get_cached_image = lambda url: None
media_cache_service.image_cache.cache_image = lambda **kw: None
scrapecreators_service.time.sleep = lambda s: None

import mcp_server

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
VIDEO_AD = {"ad_archive_id": "1", "page_id": "p1", "page_name": "Acme", "start_date": 1700000000,
            "snapshot": {"display_format": "VIDEO", "body": {"text": "hi"}, "videos": [{"video_sd_url": "http://v"}]}}


class Resp:
    def __init__(self, status, payload=None, content=b"", content_type="application/json"):
        self.status_code, self._payload, self.content = status, payload, content
        self.headers = {"content-type": content_type}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


def ad_started(ad_id, days_ago):
    return {**VIDEO_AD, "ad_archive_id": ad_id, "start_date": int(time.time() - days_ago * 86400)}


AGED = [ad_started("new", 2), ad_started("old", 400), ad_started("mid", 60)]
PAGES = [{"name": "ClearAcme", "page_id": "222", "ig_followers": 9000, "verification": "BLUE_VERIFIED"},
         {"name": "Acme Store", "page_id": "111", "ig_followers": 10},
         {"name": "Acme Old", "page_id": "333", "page_is_deleted": True}]

calls = []


def fake_get(url, headers=None, params=None, timeout=None):
    calls.append((url, dict(params or {})))
    if "search/ads" in url:
        if params["query"] == "aged":
            later = "cursor" in params
            return Resp(200, {"searchResultsCount": 3, "searchResults": [] if later else AGED, "cursor": None if later else "next"})
        first = sum("search/ads" in u for u, _ in calls) == 1
        return Resp(502) if first else Resp(200, {"searchResultsCount": 999, "searchResults": [VIDEO_AD], "cursor": None})
    if "search/companies" in url:
        return Resp(200, {"searchResults": PAGES if params["query"] == "Acme" else []})
    if "company/ads" in url:
        if params["pageId"] == "111":
            return Resp(200, {"results": [VIDEO_AD], "cursor": None})
        return Resp(400, {"error": "bad page id"})
    return Resp(200, content=PNG, content_type="image/png")


requests.get = fake_get


async def main():
    async with connect(mcp_server.mcp._mcp_server) as c:
        tools = {t.name for t in (await c.list_tools()).tools}
        assert {"search_meta_ads_by_keyword", "get_playbook"} <= tools and "analyze_ad_videos_batch" not in tools, tools
        assert len((await c.list_prompts()).prompts) == len(mcp_server.PLAYBOOKS) == 11

        # Every tool call a playbook writes uses that tool's real parameters.
        schemas = {t.name: t.inputSchema["properties"] for t in (await c.list_tools()).tools}
        for job, text in mcp_server.PLAYBOOKS.items():
            for name, args in re.findall(r"(\w+)\(([^)]*)\)", text):
                if name in schemas:
                    assert set(re.findall(r"(\w+)=", args)) <= set(schemas[name]), (job, name, args)

        # Descriptions and instructions say what tools return, not how the model must behave.
        for text in [t.description for t in (await c.list_tools()).tools] + [mcp_server.INSTRUCTIONS]:
            for pat in (r"\bMUST\b", r"\bREQUIRED\b", r"\bALWAYS\b", r"BEFORE starting", r"follow it", r"get_playbook first"):
                assert not re.search(pat, text), (pat, text[:60])

        r = await c.call_tool("get_playbook", {"job": "competitor watch"})
        assert r.content[0].text.startswith("PLAYBOOK: competitor_watch")

        # Keyword search: a 502 is retried once; "video" maps to upstream's enum; page fields always present.
        r = json.loads((await c.call_tool("search_meta_ads_by_keyword", {"query": "shoes", "media_type": "Video"})).content[0].text)
        assert r["success"] and r["count"] == 1 and r["total_matches"] == 999, r
        assert r["results"][0]["page_id"] == "p1" and r["results"][0]["page_name"] == "Acme"
        assert [p["media_type"] for u, p in calls if "search/ads" in u] == ["VIDEO", "VIDEO"]

        r = json.loads((await c.call_tool("search_meta_ads_by_keyword", {"query": "shoes", "sort_by": "impressions"})).content[0].text)
        assert not r["success"] and "total_impressions" in r["message"]

        # min_duration_days drops young ads; newest/longest_running sort the fetched ads locally (upstream gets
        # total_impressions); a list cut by limit returns no cursor, since the upstream one would skip the cut ads.
        search = lambda **kw: c.call_tool("search_meta_ads_by_keyword", {"query": "aged", **kw})
        r = json.loads((await search(min_duration_days=30, sort_by="newest")).content[0].text)
        assert [a["ad_id"] for a in r["results"]] == ["mid", "old"] and "among the ads fetched" in r["message"], r
        assert calls[-1][1]["sort_by"] == "total_impressions"
        r = json.loads((await search(sort_by="longest_running", limit=2)).content[0].text)
        assert [a["ad_id"] for a in r["results"]] == ["old", "mid"] and r["cursor"] is None, r
        assert json.loads((await search(limit=3)).content[0].text)["cursor"] == "next"
        await search(min_duration_days=30)
        assert calls[-1][1]["sort_by"] == "total_impressions"  # relevancy only returns last-month ads
        for bad in ({"min_duration_days": 0}, {"min_duration_days": 30, "sort_by": "relevancy_monthly_grouped"}):
            assert not json.loads((await search(**bad)).content[0].text)["success"], bad

        # A failed lookup in a batch stays visible instead of reading as "no ads".
        r = json.loads((await c.call_tool("get_meta_ads", {"platform_ids": ["1", "2"]})).content[0].text)
        assert r["results"]["1"] == {"error": "400"} and r["batch_info"]["failed"] == 2 and "failed" in r["message"], r

        # Brand names resolve to the best name match (not the verified near-miss, not a deleted page); IDs pass through.
        r = json.loads((await c.call_tool("get_meta_ads", {"brand_name": "Acme"})).content[0].text)
        assert r["count"] == 1 and "'Acme' -> Acme Store (page_id 111), other candidates: ClearAcme (222)" in r["message"], r
        assert "333" not in r["message"]
        r = json.loads((await c.call_tool("get_meta_ads", {"platform_ids": ["Acme", "Nope", "2"]})).content[0].text)
        assert set(r["results"]) == {"111", "2"} and "'Nope': no Meta page matches" in r["message"], r
        r = json.loads((await c.call_tool("get_meta_ads", {"brand_names": ["Nope"]})).content[0].text)
        assert not r["success"] and "Could not resolve" in r["message"], r

        # The image comes back as an image block the model can see.
        r = await c.call_tool("analyze_ad_image", {"media_url": "http://img", "ad_id": "9"})
        assert [b.type for b in r.content] == ["text", "image"] and not r.isError
        assert "?id=9" in json.loads(r.content[0].text)["ad_library_url"]


asyncio.run(main())

# Diff: first fetch is a baseline, inside 24h keeps it, 24h+ later reports new and dropped.
t0 = datetime(2026, 11, 1, tzinfo=timezone.utc)
ads = lambda *ids: [{"ad_id": i, "start_date": "2026-10-01T00:00:00"} for i in ids]
assert "baseline saved" in ad_history.changes("k", ads("1", "2"), t0)["note"]
assert "under 24h" in ad_history.changes("k", ads("3"), t0 + timedelta(hours=2))["note"]
later = ad_history.changes("k", ads("2", "3"), t0 + timedelta(days=2))
assert later["new_since_last_fetch"] == ["3"] and later["dropped_since_last_fetch"] == 1 and later["since_last_fetch"] == "2026-11-01"
recent = [{"ad_id": "n", "start_date": "2026-11-05T10:00:00"}, {"ad_id": "o", "start_date": "2026-09-01T10:00:00"}]
assert ad_history.launched_recently(recent, t0 + timedelta(days=6)) == ["n"]

print("tool tests passed")
