# Changelog

v1.3.0 · Dec 22 · Facebook

## Works without an API key

### new
- **Keyless mode:** with no `SCRAPECREATORS_API_KEY`, the first data tool call returns a sign-in link to hosted Proxy (free, 20 credits a day). After sign-in, `get_meta_ads`, `get_meta_platform_id`, `search_meta_ads_by_keyword`, `analyze_ad_image` and `analyze_ad_video` run there; the token is saved in `~/.config/proxy-ads-mcp/`. Set a key to run on your own, or `PROXY_HOSTED_FALLBACK=0` to turn it off.
- **Install commands in tips:** the hosted Proxy tip now shows on the 3rd call too, and names the install command for the client in use (Claude Code, Cursor, Codex). Credit, rate-limit and missing-Gemini-key errors say the same.

### fixed
- **`npx` install works on a stock Python:** the first launch installs the Python packages into its own virtual environment, so Homebrew, Debian and Ubuntu Pythons no longer block it. Set `PYTHON_PATH` to use your own.

v1.2.0 · Nov 30 · Facebook

## Brand names in, proven ads out

Three things we kept doing by hand in the hosted version are now in the self-hosted one too.

### new
- **Brand names straight into `get_meta_ads`:** pass `"Nike"` instead of a page ID and it picks the best-matching page, then tells you which one and the runners-up. IDs still work, and so do `brand_name` and `brand_names`.
- **Proven ads in keyword search:** `min_duration_days` keeps only ads that have run that long, and `sort_by` takes `longest_running` and `newest`. Both work on the ads fetched, not the whole library, and the result says so.
- **Six more playbooks:** `validate` (go or no-go on a product), `digital_offer` (courses and info offers), `ad_audit` (one brand against its category), `creative_refs` (swipe files), `holiday_teardown` (Black Friday and other seasons) and `contact_sheet` (a creative brief with its reference ads). Eleven in all. The first five got sharper too.

### fixed
- **Better page matches:** `get_meta_platform_id` now lists the closest name match first, then the biggest audience. Deleted pages are left out.
- **No skipped ads on the next page:** when keyword search trims results to your `limit`, it no longer hands back a cursor that would jump past the trimmed ads.
- **Plainer tool descriptions:** each one now says what the tool returns, instead of telling your AI what it must do.

Upgrade: `git pull && ./venv/bin/pip install -r requirements.txt`, then restart your MCP client.

Rather skip the keys and the server? [Proxy](https://useproxy.dev/me/selfhost-facebook?utm_source=github&utm_medium=release&utm_campaign=facebook-ads-library-mcp) is the hosted version: all four libraries in one connection, 20 free credits a day.

v1.1.0 · Nov 20 · Facebook

## Keyword search, and what changed since last week

331 of you starred this repo, and video analysis had quietly stopped working. So we fixed it, then added the three things people ask for most.

### new
- **Search ads by keyword:** `search_meta_ads_by_keyword` finds ads from any advertiser by topic, product or phrase. Filter by country, format, dates and status. Useful when you don't know who's advertising yet.
- **See what's new since your last pull:** fetch a brand again a day or more later and the result lists its new ads and how many stopped. Ads launched in the last 7 days show up on the first pull too.
- **Playbooks:** five step-by-step methods in your client's prompt menu: video scripts, competitor teardowns, product hunting, prospect lists and a weekly competitor watch. Or just ask, and the model loads the right one.
- **Google, LinkedIn and TikTok, self-hosted too:** the same setup now covers [Google](https://github.com/proxy-intell/google-ads-library-mcp), [LinkedIn](https://github.com/proxy-intell/linkedin-ads-library-mcp) and [TikTok](https://github.com/proxy-intell/tiktok-ads-library-mcp). Run one, or all four side by side.

### fixed
- **Video analysis works again:** the Gemini model it used was retired. It now defaults to `gemini-3.1-flash-lite`, and `GEMINI_MODEL` in `.env` switches it.
- **Image analysis works again:** `analyze_ad_image` failed on every call. Now your AI actually sees the image instead of a wall of base64.
- **No more false "no ads":** a failed lookup used to look like a brand with zero ads. It now says it failed, and retries once first.

### removed
- **Batch video analysis:** past a few videos it silently dropped results. Call `analyze_ad_video` per ad instead.

Upgrade: `git pull && ./venv/bin/pip install -r requirements.txt`, then restart your MCP client.

Rather skip the keys and the server? [Proxy](https://useproxy.dev/me/selfhost-facebook?utm_source=github&utm_medium=release&utm_campaign=facebook-ads-library-mcp) is the hosted version: all four libraries in one connection, 20 free credits a day.
