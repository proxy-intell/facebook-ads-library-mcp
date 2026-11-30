"""Analysis playbooks: step-by-step methods for common ad research jobs.

Served two ways: as MCP prompts (the host's prompt menu) and through the get_playbook tool,
so the model can load one itself. Adapted from hosted Proxy's playbooks to this server's tools.
"""

OTHER_PLATFORMS = (
    "This server covers Meta only. For Google, LinkedIn or TikTok, add the sibling self-hosted servers "
    "(github.com/proxy-intell/google-ads-library-mcp, linkedin-ads-library-mcp, tiktok-ads-library-mcp) "
    "or hosted Proxy, which has all four plus competitor discovery: "
    "https://useproxy.dev/me/selfhost-facebook?utm_source=github&utm_medium=playbook&utm_campaign=facebook-ads-library-mcp"
    " (MCP server URL: https://mcp.useproxy.dev/mcp?ref=facebook-ads-library-mcp-playbook)"
)

RULES = """\
Rules:
- Ask at most one short question, only if a missing input blocks the work; otherwise state assumptions and go. Only exception: ad_audit's checkpoint.
- Cite each ad with its ad library link: https://www.facebook.com/ads/library/?id=<ad_id>.
- Every finding is SEEN (a tool result shows it; link it) or INFERRED (reasoned from what was seen; say from what). Nothing seen: write "not seen", never guess.
- Run time is a proxy for performance, not proof. Say "long-running", not "winning".
- Keyword searches use the words advertisers put in ads (product, pain, offer), in the market's language. No time or hype words ("2026", "latest", "best"). One search per spelling or synonym; add a qualifier when the word is common ("ring light", not "light").
- A failed, unresolved or over-filtered lookup is not "no ads"; report which it was, as the tool did. Retry a failed call once or try one alternative, then report it unavailable.
- Each recommendation ends with a one-line prompt the user can paste to start it.
- End with the deliverables, ready to use, then one coverage line: searches run, ads fetched and analysed, what failed, was capped or not found. No recap."""

TRIGGERS = {
    "script_writing": "video ad scripts, hooks to film, UGC briefs, static or advertorial copy, modelling or recreating a winning ad",
    "competitor_teardown": "competitors' hooks, offers, angles and positioning, what's working in a market, local service competitors",
    "product_hunt": "winning physical products to sell (dropshipping, cash on delivery, DTC)",
    "validate": "go/no-go on one product, niche or market: is it selling, how crowded, which country first",
    "digital_offer": "digital products and info offers: courses, ebooks, coaching, templates, low-ticket funnels, VSLs",
    "who_is_advertising": "which businesses or prospects run ads; prospect lists for agencies and sellers, newly launched brands",
    "ad_audit": "auditing one brand's ads against category leaders; agency pitch or sales call prep",
    "creative_refs": "ad inspiration and swipe files: static ad references, design ideas, visual patterns",
    "holiday_teardown": "seasonal campaigns (Black Friday, Christmas, 11.11, Ramadan, Valentine's): what ran when, what to run",
    "competitor_watch": "tracking competitors, what's new since last time, weekly updates",
    "contact_sheet": "creative, design, shoot or video briefs, mood boards, contact sheets of reference ads for a designer, editor or creator",
}

_BODIES = {
    "script_writing": """\
PLAYBOOK: script_writing. Original ad scripts built on structures that have run for months.
Inputs: product, audience, offer. Infer missing ones from the conversation and state them.

Method:
1. Find 3-5 long-running video ads. Named brands: get_meta_ads(platform_ids=["Brand A", "Brand B"], limit=50) and keep VIDEO ads with the oldest start_date. No names: search_meta_ads_by_keyword(query="<problem or product type>", media_type="video", min_duration_days=60, sort_by="longest_running", country="<XX>"). Under 3 results: retry with min_duration_days=30 and say so. A specific ad the user named is source 1.
2. Pick for spread: different formats and hook tactics, not five cuts of one ad.
3. analyze_ad_video(media_url="<media_url>", brand_name="<page_name>", ad_id="<ad_id>") on each.
4. Beat-map each source with seconds per beat: hook 0-3s, problem, mechanism, proof, offer, CTA. Note format (talking head, UGC, demo, founder, voiceover on b-roll), cut pace, on-screen text, when the product first appears.
5. Customer language: from the transcripts, list the pains, objections and phrases buyers would say. Reuse the ideas, never the words.

Statics or advertorials instead of video: in step 1 use media_type="image"; in step 3 analyze_ad_image(media_url="<media_url>", ad_id="<ad_id>"); map headline, visual, proof, offer, CTA instead of beats.

Look for: what the first 3 seconds do (callout, pattern interrupt, bold claim, visible result) and whether line, text and image agree; how fast the problem lands; what makes the mechanism believable; proof type (demo, number, testimonial, before/after). Structure transfers; copy does not.

Write ORIGINAL scripts for the user's product. Borrow structure and pacing only. Never reuse source wording, claims, names or numbers. Tag any claim the user must substantiate [verify].

Output:
- Sources: link, run time, format, one-line beat map each.
- 3 scripts, 15-45s, each naming its source structure and why it fits. Per script a table: timecode | spoken line | on-screen text | shot notes.
- 5 alternative hooks: opening line, on-screen text, first visual, hook tactic.
- Shoot notes: talent, setting, props, 9:16, burned-in captions.
- Statics instead: 3 concepts, each headline | subhead | visual brief | body | CTA.""",

    "competitor_teardown": """\
PLAYBOOK: competitor_teardown. How competitors sell on Meta: angles, hooks, offers, formats, gaps.
Inputs: competitors or market, the user's own brand if any, country if named.
Modes: quick (steps 1-3, no analysis) when the user wants a fast look; full otherwise.

Method:
1. No names: search_meta_ads_by_keyword(query="<market or product>", sort_by="total_impressions") and keep the 3-6 page_names that recur.
2. All brands in one call: get_meta_ads(platform_ids=["A", "B", "C"], limit=50). Brand names resolve to each top-ranked page: check the resolved-pages note.
3. Tag every ad: angle (pain, aspiration, social proof, us-vs-them, mechanism, price, identity, urgency, authority), offer (discount, trial, bundle, guarantee, free shipping, none), format (IMAGE, VIDEO, DCO).
4. Analyse the 2-3 oldest still-running ads per brand: analyze_ad_video(media_url="<media_url>") or analyze_ad_image(media_url="<media_url>"). From transcripts, note the pains, objections and buyer phrases each brand leans on.

Local service businesses (contractors, clinics, studios, venues): find them with search_meta_ads_by_keyword(query="<service> <city>", country="<XX>"), keep pages whose name or copy places them in the area, and note lead-form ads with their offer.

Look for: angles a brand keeps funding for months versus ones it tests and kills; one angle across several brands (proven but crowded); offers only in new ads (a push or a test); claims nobody makes.

Output:
- Angle x brand table: ad count and longest run in days.
- Long-running ads: brand, angle, offer, format, run time, link.
- Customer language: top pains, objections, phrases (full mode).
- Gaps: angles, offers, formats nobody runs.
- 5 angles to test, one line each, tied to an ad or a gap.""",

    "product_hunt": """\
PLAYBOOK: product_hunt. Physical products other stores are scaling with Meta ads, and how crowded each is.
Use when: finding products to sell. One product or niche to judge: get_playbook(job="validate") covers it.
Inputs: country, niche or problem space, price range, products already tested (exclude them and close variants). No niche: start from 3-4 broad problems.

Method:
1. Per product type, in the market's language: search_meta_ads_by_keyword(query="<keyword>", country="<XX>", min_duration_days=30, sort_by="longest_running", limit=60). Run 3-6 keywords; multi-word product names add search_type="keyword_exact_phrase". Cash-on-delivery markets: also search the local COD phrase.
2. Group by page_id and filter:

| Keep | Drop |
| a store pushing one product | household brands, marketplaces |
| several ads, oldest 30+ days, some launched in the last 30 | a single ad under 7 days old |
| a problem-solving item with a visible demo | products on the already-tested list |

3. Shortlist 5-10 advertisers in one call: get_meta_ads(platform_ids=["<page_id>", "<page_id>"], country="<XX>", limit=50). Per advertiser: ads fetched (write >= N when it hit the limit), oldest active start_date, launches in the last 30 days.
4. One creative per product: analyze_ad_image(media_url="<media_url>") or analyze_ad_video(media_url="<media_url>") for offer, price, bundle, guarantee, angle. Price often lives only on the landing page: say when it is not visible.

Look for (all inference): old ads still running plus fresh launches = scaling; several unrelated stores on one item = proven demand, rising saturation; one old ad, nothing new = coasting; only ads under 30 days = a test. Note angles and offers nobody uses on the product yet.

Output:
- Ranked table: product | advertiser | ads fetched | oldest active ad | launches last 30d | offer / price | link.
- Saturation per product: low / medium / high, labelled inference, with the reason (distinct advertisers, volume, age).
- Top 3 picks and the angle or offer to enter with.
- What ads cannot show: sales, revenue, margins, supplier prices, returns. Say it plainly.""",

    "validate": """\
PLAYBOOK: validate. Go / no-go on one product, niche or market, from live Meta ad evidence.
Use when: "does X sell in <country>", "is X saturated", "which country first", a go/no-go before a test.
Inputs: the product or niche, the countries, price point if known.

Method:
1. Per country, in its language, 2-4 keyword variants: search_meta_ads_by_keyword(query="<product>", country="<XX>", status="ALL", sort_by="longest_running", limit=30). Multi-word names: search_type="keyword_exact_phrase".
2. Dedupe by ad_id across the variant searches. Drop off-topic rows, marketplaces and household brands. Group by page_id. Per country: distinct advertisers, active ads, oldest active start_date, ads started in the last 30 days, offers and prices seen.
3. Top 3 advertisers per country in one call: get_meta_ads(platform_ids=["<page_id>", "<page_id>"], country="<XX>", limit=30) for library depth and recent launches.
4. One creative per leading advertiser: analyze_ad_video(media_url="<media_url>") or analyze_ad_image(media_url="<media_url>") for angle and offer.

Verdict per country (INFERRED, say so):
- Go: several advertisers with ads 30+ days old still running, plus fresh launches; offers not all identical.
- Go with an angle: crowded (8+ advertisers on one offer), but an angle, offer or format nobody runs.
- No-go: nobody keeps ads running 30+ days, or one dominant seller with a deep library and nothing new from anyone else.
- Not enough data: under 3 relevant ads; say which searches ran.

Output:
- Table: country | advertisers | active ads | oldest active | launches 30d | common offer / price | verdict.
- Verdict per country, one-line reason, links to the ads behind it.
- For each go: the entry angle and the gap it uses.
- What ads cannot show: sales, margins, supplier cost, returns.""",

    "digital_offer": """\
PLAYBOOK: digital_offer. Digital products and info offers that keep paying for Meta ads, and how they sell.
Use when: courses, ebooks, templates, coaching, memberships, challenges, low-ticket offers, VSL or webinar funnels, info products.
Inputs: market (country, language), niche or problem, price tier if known (low-ticket, mid, high-ticket).

Method:
1. 3-6 searches in the market's language, problem plus a format word (course, ebook, guide, method, challenge, masterclass, template, program): search_meta_ads_by_keyword(query="<problem> <format word>", country="<XX>", min_duration_days=30, sort_by="longest_running", limit=30).
2. Group by page_id and filter:

| Keep | Drop |
| a creator or small brand selling one offer | universities, big platforms, apps, SaaS |
| ads 30+ days old still running | a single ad under 7 days old |

3. Shortlist 5-8 sellers in one call: get_meta_ads(platform_ids=["<page_id>", "<page_id>"], country="<XX>", limit=30). Per offer: ads fetched, oldest active, launches in the last 30 days.
4. Top creative per offer: analyze_ad_video(media_url="<media_url>") or analyze_ad_image(media_url="<media_url>"). Extract: promise (result plus timeframe), mechanism name, price and anchor, bonuses, guarantee, urgency, funnel type (direct sale, VSL, webinar, quiz, DM or WhatsApp, lead magnet). Price and bonuses often live only on the sales page: say when not visible.

Look for: the promise everyone makes versus one nobody makes; named mechanisms; low-ticket front ends feeding a bigger offer; DM and WhatsApp funnels; one offer relaunched with fresh creatives (a seller scaling).

Output:
- Table: offer | seller | format | promise | price or not seen | funnel | oldest active ad | launches 30d | link.
- 3 offer patterns that keep running, each with links to its ads.
- An original offer brief for the user: promise, mechanism name, format, price and anchor, bonuses, guarantee, funnel, first 3 hooks.
- What ads cannot show: sales, refunds, revenue.""",

    "who_is_advertising": """\
PLAYBOOK: who_is_advertising. Which businesses on a list run Meta ads, and an opener for each.
Inputs: business names. Only a market given: build the list from search_meta_ads_by_keyword(query="<service> <city>", country="<XX>"). Newly launched brands: search_meta_ads_by_keyword(query="<category>", country="<XX>", sort_by="newest", limit=30), group by page_id, then get_meta_ads(platform_ids=["<page_id>", "<page_id>"], limit=50) and keep pages whose oldest ad started inside the window asked. A page that hit the limit may be older: not new.

Method:
1. Whole list in one call: get_meta_ads(platform_ids=["Business 1", "Business 2"], limit=25). Names resolve to each top-ranked page: check the resolved-pages note, and if a page is wrong (same name, other city), re-call with the right page_id from get_meta_platform_id(brand_names=["Business 1"]).
2. Per business: ad count, newest start_date, oldest still running, format mix.
3. Read 2-3 ads per advertiser for one factual opener.

Status per business: yes / no (lookup worked, nothing running) / not found (no page matched) / error (retry once, then report). Not found and error are never "no".

Look for: advertisers on one stale creative; no offer in the copy; non-advertisers whose competitors advertise. Facts, not guesses about results.

Output:
- Table: business | Meta status | ads fetched (>= when capped) | newest ad | format mix | pitch opener with ad link.
- Top 5 to contact first, one line why each. A deeper look at one: get_playbook(job="ad_audit").""",

    "ad_audit": """\
PLAYBOOK: ad_audit. One brand's Meta ads audited against category leaders, for a pitch or sales call.
Use when: audit a prospect's or client's ads, find mistakes, prep a pitch or cold call, benchmark against leaders.
Inputs: the brand, its market (country), 2-3 leaders to benchmark (else propose them).

Checkpoint: the default is NOT to ask. Only when the user is plainly present in a live conversation and no leaders were given, name the ones you would benchmark and ask "Am I missing someone?" Otherwise state the assumed market and leaders in one line and go.

Method:
1. The brand: get_meta_ads(platform_ids=["<brand>"], limit=30); national scope, add country="<XX>".
2. Leaders: none given, search_meta_ads_by_keyword(query="<category>", country="<XX>", sort_by="total_impressions") and keep the 2-3 page_names with the most ads. Then get_meta_ads(platform_ids=["<leader>", "<leader>"], limit=30).
3. Analyse 2-3 of the brand's ads and 1-2 per leader: analyze_ad_video(media_url="<media_url>") or analyze_ad_image(media_url="<media_url>").
4. Score each check, SEEN with a link or "not seen":

| Check | Weak sign |
| Volume and freshness | under 5 active ads, nothing launched in 30 days, one creative carrying everything |
| Format mix | images only, or no short video |
| Hook | the first line or frame is about the brand, not the buyer |
| Offer | no offer, or the same offer on every ad |
| Proof | no number, review, demo or before/after |
| Versus leaders | angles or formats the leaders keep running that the brand lacks |

Look for: the 3 fixes with the biggest likely upside. Facts first; no guesses about results. Keep the tone neutral: the brand may see it.

Output:
- Scorecard: check | brand | leaders | evidence link.
- Top 3 issues, each: what is wrong (SEEN), why it likely costs them (INFERRED), the fix, and a leader ad that does it right.
- 3 approaches the prospect could take, each a different direction (not the fixes reworded): the move, the SEEN evidence behind it with a link, the first test.
- Pitch outline: opener with an ad link, 3 issues, 3 quick wins, one test to propose.""",

    "creative_refs": """\
PLAYBOOK: creative_refs. A swipe file of Meta ad references, grouped by visual pattern.
Use when: inspiration, static ad references, design ideas, mood boards, "show me good ads for X".
Inputs: what the references are for (product, medium: static, video, carousel), named brands or a category, market.

Method:
1. Named brands: get_meta_ads(platform_ids=["Brand A", "Brand B"], limit=50) and keep IMAGE and DCO ads (VIDEO for video references). A category: search_meta_ads_by_keyword(query="<category>", media_type="image", min_duration_days=30, sort_by="longest_running", country="<XX>"); media_type="video" for video references.
2. Keep long-running ads. Drop near-duplicates, and plain catalogue shots unless asked.
3. analyze_ad_image(media_url="<media_url>", ad_id="<ad_id>") on 6-12 picks: layout, headline device, colour, type, visual proof, offer placement. Video picks: analyze_ad_video(media_url="<media_url>").
4. Group into 4-6 patterns, such as big-number headline, before/after split, UGC screenshot, product on bold colour, fake notification, comparison table.

Look for: patterns several brands use (proven); a pattern one brand repeats across many ads (house style); patterns absent from the user's category (room to stand out).

Output, per pattern: name, why it works in one line, its ads as links, and a design brief for the user's product (layout, headline, visual, colour, copy). Show more ads, write less.""",

    "holiday_teardown": """\
PLAYBOOK: holiday_teardown. What brands ran on Meta for a season, week by week, and what to run.
Use when: Black Friday, Cyber Monday, Christmas, 11.11, Singles' Day, Ramadan, Valentine's, back to school, any sale season.
Inputs: brands or a category, the season, the market. Window: 6 weeks before the day to 1 week after.

Method:
1. Last season: search_meta_ads_by_keyword(query="<category or brand> <season word>", country="<XX>", status="ALL", start_date="<last year's window start>", end_date="<last year's window end>", sort_by="total_impressions"), with season words in the market's language. For named brands keep rows whose page_id is theirs. Always set sort_by: the default only returns ads from the last month. Meta keeps stopped ads only when they ran in the EU (about a year) or are political; outside the EU, last season's ads are usually gone, so report last season as not seen there.
2. This season so far: get_meta_ads(platform_ids=["A", "B", "C"], country="<XX>", limit=50) and keep ads whose start_date falls in this year's window; a category: the step 1 search with start_date="<this year's window start>".
3. Per ad: week started (weeks before the day), weeks live, offer in the copy (% off, bundle, gift, free shipping, early access), format. Analyse the top 2-3 per brand: analyze_ad_video(media_url="<media_url>") or analyze_ad_image(media_url="<media_url>").
4. Per brand: launches per week, prep start (first seasonal ad), peak launch week, when the offer changed (teaser, sale, last chance), anything still running after the day.

Look for: who starts early and with what (teaser, waitlist, early access); offer depth by week; a creative refresh at the peak versus one creative all season; this season's start versus last season's at the same point.

Output:
- Timeline table: brand | prep start | peak week | ads launched | offers by phase | formats.
- Per brand: the season in 3 lines, with links per phase.
- This season versus last: who is earlier, later, quieter.
- A week-by-week plan for the user: what to launch when, offer per phase, formats, 3 hooks.""",

    "competitor_watch": """\
PLAYBOOK: competitor_watch. What competitors launched, dropped and kept since last time.
How the diff works: get_meta_ads remembers each page's last fetch (same country and limit). A re-fetch 24h+ later returns changes.new_since_last_fetch and changes.dropped_since_last_fetch; changes.launched_last_7d lists ads started in the last 7 days, even on a first run. The first run is the baseline: say so and report the last-7-day launches. A run under 24h after the baseline gets no diff (the baseline is kept, so the next run covers both days).

Method:
1. get_meta_ads(platform_ids=["A", "B", "C"]) with the same country and limit as last time.
2. Per brand: new (ids), dropped (count only; ids are not listed, never guess them), still running (the rest; note long-runners that survived). "Dropped" can also mean an ad fell outside the limit: say so when the fetch hit it.
3. Analyse only the new creatives: analyze_ad_video(media_url="<media_url>") or analyze_ad_image(media_url="<media_url>").

Look for: a new angle or offer; a burst of launches (refresh, scaling, a promo); a mass drop (strategy shift, season end); the same move from several brands at once.

Then offer a weekly scheduled task in the user's assistant with a prompt like "Run the competitor_watch playbook for A, B and C with the same settings." This server sends no alerts itself.

Output per brand: launched (count, links), dropped (count), still running (count, longest-runner), what it suggests (inference). Close with 3 lines: what to respond to and what to ignore.""",

    "contact_sheet": """\
PLAYBOOK: contact_sheet. A creative brief with a contact sheet: the reference ads behind it on one labelled grid.
Use when: the user wants a creative, design, shoot or video brief, a mood board, or a contact sheet of reference ads for a designer, editor or creator.
Inputs: product, what the brief is for (static, video, UGC, carousel), audience, offer, named brands or a category, market. Infer missing ones from the conversation and state them.

Method:
1. References. Named brands: get_meta_ads(platform_ids=["Brand A", "Brand B"], limit=50, country="<XX>"). A category: search_meta_ads_by_keyword(query="<category or problem>", min_duration_days=30, sort_by="longest_running", country="<XX>"). Match the brief: media_type="image" for statics, media_type="video" for video.
2. Pick 8-16 cells: long-running, one per creative, no near-duplicates, spread across directions rather than one look.
3. Analyse each pick: analyze_ad_image(media_url="<media_url>", ad_id="<ad_id>") for statics, analyze_ad_video(media_url="<media_url>", ad_id="<ad_id>") for video. Note what to take from it: layout, hook, visual, pacing, type, offer placement.
4. Number the cells, oldest start date first. Label each: number, brand, format, days running, what to take, link.
5. An image or PDF sheet, when the user wants a file and the host can run code: download each pick's media_url at once (the links expire; a fresh get_meta_ads call returns new ones) and tile them with the host's code tools: a fixed grid, 4 columns, equal cells, the step 4 label under each, a video as its first frame with a play mark. This server does not render the file itself.

Look for: devices several brands repeat (proven); what the category never does (room to stand out); references that fit the user's format and budget, not only the slickest.

Output:
- The brief: objective, audience, single-minded message, offer, mandatories, format and specs, 3 creative directions each pointing to its sheet cells by number, do and don't, CTA.
- The contact sheet file, if made.
- Index table: # | brand | format | days running | what to take | link.""",
}

PLAYBOOKS = {job: f"{body}\n\n{RULES}\n\n{OTHER_PLATFORMS}" for job, body in _BODIES.items()}
