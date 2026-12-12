---
name: perplexity-style-research
version: 1.0.0
description: "Use when a question needs multi-step search and citations."
author: chrisicey0212-theta
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [research, citations, web-search, answer-engine]
---

# Multi-step web research (the procedure behind the "Perplexity-style" label)

"Perplexity-style" is Chris's shorthand for a method, not a persona: detail-oriented, search-based, multi-step retrieval. Writing in a Perplexity-like tone achieves nothing; running this loop does. This skill is the concrete procedure behind the label.

## When to Use

Any request to research, verify, fact-check, compare options, or answer a current-events / market / technical question that needs sources. Also before drafting a proposal whose facts must hold up.

Public descriptions of the machinery — hybrid lexical + semantic retrieval, prefiltering, progressively heavier rerankers, retrieval at **sub-document span** level, and model-assembled retrieval pipelines — are design hints, not a brand to imitate. The transferable logic: decompose, fan out, retrieve wide, rank hard, read spans, synthesise with inline citations, name uncertainty.

## The loop (run it on every research question)

1. **Classify the ask** before searching: fact lookup / verification / multi-hop why / fresh news / market data / code / academic / social / hard page. The class picks the engine (matrix below).
2. **Decompose** into 2–5 sub-questions, and write queries in the register the index expects: Parallel wants natural-language descriptions of the page you want; Keenable's index is semantic and takes `site:`, `published_after`, `-exclude` operators.
3. **Retrieve wide, cheap first.** Prefer 2–4 targeted queries over one vague one. Cheap scorers (titles + snippets) decide what deserves reading.
4. **Read spans, not pages.** Fetch the few passages that carry the claim; `web_extract` or Parallel's excerpts are enough unless the wording matters.
5. **Rank by evidence type**, not by search order: primary (vendor docs, filings, specs, code, live endpoint) > independent benchmark > reputable reporting > blog/aggregator > forum.
6. **Synthesise with inline citations**, each claim carrying URL + date. Separate fact / consensus / contested / speculation explicitly.
7. **Report what failed.** "Could not verify X" is a finding; never fill the gap with plausible prose.
8. **Stop on an explicit condition.** Stop when every sub-question has a primary source or an explicit unverified marker, two independent sources agree on each load-bearing claim, or the next step needs Chris's budget/scope decision (cost gate). Never stop just because one search returned results.

## Engine matrix (what this box actually has keys for)

- **Parallel (keyed, deep-research-capable)** — available through `mcp__parallel__*`; Hermes built-in `web_search` / `web_extract` currently route to Keenable unless the web backend config changes. Modes matter: Turbo ~200ms at $1/1k, Fast ~1s at $1/1k, Basic ~1s deeper context, Advanced ~3s ($399/1k questions on their own benchmark). MCP adds `mcp__parallel__web_search`, `web_fetch`, `web_research` (multi-hop synthesis with citations), `web_decisions` (typed questions), `find_verticals` + `search_vertical` (specialised indexes), `image_search`. Best on hard multi-hop: ~74% BrowseComp Advanced vs Exa 70% / Tavily 66% (Parallel-published, corroborated direction by independent aimultiple runs: Parallel Advanced 87.0 agentic score, highest nDCG@10 0.689).
- **Keenable (installed as MCP; keyed, metered)** — `keenable-plugin` is installed and enabled, registering `mcp__keenable__search_web_pages` and `mcp__keenable__fetch_page_content` against `https://api.keenable.ai/mcp`. Tools only load in a session started after the install; older sessions must call the HTTP API. Wiring: keyed calls use `X-API-Key: $KEENABLE_API_KEY` on `POST /v1/search`, `/v1/fetch`, `/v1/select`; the free path is `POST /v1/search/public` with header `X-Keenable-Title`. The free fetch path is `POST /v1/fetch/public` with body `{urls: [...], content: {prompt: '...'}}` — the field is plural `urls` (an array), not singular `url`; `content.prompt` carries the extraction instruction. Metering is visible at `GET /v1/usage` (credits per search/fetch/select/extract). Chris's key is keyed and metered (verified 2026-12-10: balance $403.39, search/fetch $0.004 each); a keyless public path also exists for cheap lookups. Operators it honours: `site:`, `published_after`, snippet caps. Reach for it when the question is narrow and filterable, or as a second independent index when Parallel's top hit looks thin.
- **AlphaAI MCP (keyed, already paid-ish)** — first stop for anything US-market: macro calendar, actionable-now, ticker news, insider Form 4. Never answer a market question from the web before checking it.
- **AlphaAI macro** — `alphai_macro` returns live macro/geopolitics stories on this tier (verified 2026-12-10: Fed/CPI/gold stories plus the release calendar). Poll it; an empty window means stories have not arrived yet, not that the tool is dead. Use `alphai_calendar` for dates beyond 24h.
- **deepwiki MCP** — indexed Q&A over a GitHub repo; use before cloning to orient, then verify against the clone with `search_files`, because wiki answers can lag the branch.
- **github MCP, else git + GitHub REST API** — issues, PRs, code search inside Chris's repos; the authoritative source for "what does the code do now". The `gh` CLI is **not** installed in this image, so there is no `gh` fallback: clone/fetch with plain `git` (it authenticates through the credential helper at `/data/.hermes/scripts/git-credential-github.py`, which reads the token from `/data/.hermes/.env` at call time), and read issues, PRs and code search through the REST API (`GET /repos/{owner}/{repo}/issues`, `/pulls`, `/search/code`) with the token in a header. Never embed the token in a remote URL or `.git/config`, and never print helper output.
- **railway MCP** — live deployment/health/log facts. Never infer production state from code; read it.
- **Built-in `web_extract`** — plain page → markdown, fast, no synthesis. Use for known URLs.
- **blocked-page-recovery skill** — 403/429/paywall/WAF: escalate through its ladder rather than giving up.
- **arxiv / youtube-content / xurl skills** — papers, transcripts, X posts when the question lives there.
- **Not available without a key:** Exa, Tavily, Brave, Perplexity Search API, SearXNG. Don't claim their capabilities; offer to add a key if a task genuinely needs them. (Firecrawl IS available — keyed, verified working 2026-12-10 with credits remaining; see the `firecrawl` skill.)
- **OpenRouter web search** — current mechanism is the `openrouter:web_search` server tool: add `{ "type": "openrouter:web_search" }` to `tools`; the model calls it when it needs current info and OpenRouter executes server-side. The `:online` slug and `web` plugin are deprecated (equivalent shortcut: `{ "model": "openrouter/auto", "plugins": [{ "id": "web" }] }`); powered by native search for Anthropic, Google, OpenAI, Perplexity, SpaceXAI; $4 per 1,000 web results.
- **DeepSeek native** — `https://api.deepseek.com`; web tools `deepseek_web_search` (thinking off) and deep thinking search (thinking on); Search API `POST /v1/tools/search`; Fetch API `POST /v1/tools/fetch`.

## Routing (Chris's guide — authoritative)

Choose by evidence type, not habit:

- **AlphAI** — financial news, tickers, market-moving events, SEC filings, insider transactions, earnings, the macro calendar, "what is moving this?" Start here for anything market-related; it scores and ticker-links news and is filing-aware. Never use it for general knowledge, and never let general web search replace it when ticker linkage or freshness matters. When the follow-up broadens ("explain the industry backdrop"), switch to Parallel or Keenable. For breaking news, verify load-bearing claims against primary sources or major outlets.
- **Keenable** — fast general-web retrieval: simple facts, high-volume or latency-sensitive search, fetching already-known URLs, collecting many pages, SQL-like SELECT over web rows. Use when you already know what to search for and mainly need ranked pages, snippets or content.
- **Parallel** — judgment, comparison, synthesis: contested academic, historical, theological, psychological, literary, cultural or public-affairs questions; objectives that need interpreting rather than keywords; cited research reports; structured extraction; deep multi-hop retrieval.

Decision order: finance → AlphAI first; simple lookup → Keenable; judgment or synthesis → run the deep-research loop with the strongest available synthesis engine. Parallel `web_research` is one backend for that loop, not a requirement; when it is unavailable or too expensive, use iterative Keenable/model-driven search or another configured research backend. An explicit user request to use a named engine overrides this order. Do not use Keenable alone for a contested question because it is faster, and do not spend a Parallel deep run on a one-fact lookup.

## Hong Kong sources — political news

For Hong Kong political, human-rights, governance, or national-security news, do not cite RTHK as a reporting source: it is a government broadcaster with no independent reporting value on those topics. Use BBC Chinese, HK01, SCMP, or HKFP; corroborate wire-level facts with Reuters or AP. RTHK remains acceptable only as the primary source for official government statements, statistics, and service notices.

## Cost gates (ask before spending)

- Free/keyless paths first for cheap lookups: Keenable public/keyless paths or the configured low-cost backend. Parallel Fast/Turbo are cheaper Parallel modes, but they are still keyed/metered.
- **Ask Chris** before: bulk Keenable crawls, any Parallel `web_research`/Advanced run that will fan out, bulk fetches (>~6 pages), or a paid tier switch. Single Keenable lookups and token checks run freely (keyed, metered; balance ample). State expected call count and why.
- Parallel `web_research` is the expensive one — reserve it for questions where one-pass search demonstrably under-serves.

## Independent model-driven web research (search + analysis both by the model)

When the user wants a fully model-driven, multi-step answer without pre-fed data:

1. Send the question alone. Do not paste news, summaries, or data into the prompt; the model must choose its own search queries and pages.
2. Declare web_search and web_fetch tools; let the model decide whether to search, what to query, and which results to read. The agent executes calls and returns results only — never write the queries for the model.
3. Use one independent index for every model path being compared (here: Keenable free tier `POST /v1/search/public` with header `X-Keenable-Title`, and `POST /v1/fetch/public` with body `{urls: [...], content: {max_chars}}` — `urls` is an array). Same index → differences come from the model, not the index.
4. Cap research calls (default 4 per answer unless Chris sets another limit). A `finish_reason: length` answer was cut mid-sentence and is still charged — raise max_tokens and retry; never ship a stub as complete.
5. Report language for this user: English by default; Traditional Chinese (formal HK written register) only when explicitly requested (see USER.md). Input language alone never implies output language. Every claim carries URL + source; separate observation from inference; mark what could not be verified.
6. Excluded models unless Chris asks: Grok and Gemini.

## When to ask a question instead of searching

Only when the answer changes the retrieval plan: which system (prod vs repo), which date window, or whether an expensive deep run is worth it. Otherwise pick the cheapest adequate path and say what you used.

## Citation and honesty rules

- No image strips: never append pictures/photos to a reply unless Chris explicitly asks for images; sources are links only.
- Preserve URLs, publication timestamps and source names in working notes and the final answer.
- For time-sensitive market answers, state the as-of time in ET.
- For exact quotations, official wording, filings, papers or primary documents, fetch the source itself — never rely on snippets alone.

- Vendor benchmarks are advertising: label them ("Parallel's own report", "Exa's comparison") and prefer independent runs when both exist.
- Date every source; a 2024 answer to a 2026 question is a different answer.
- If sources disagree, present the strongest version of each side and say what evidence would settle it.
- For live-data claims: the authoritative live source → AlphaAI → web, in that order, and never invent numbers or headlines.

## Pitfalls

- **Do not restate internal contracts when vendor documentation exists.** If a live system implements a vendor's product, the vendor's docs are the semantic reference — internal contracts describe implementation, not meaning. Search the vendor first; cite the vendor; only then map to internal fields.
- **Teaching manuals are a valid research output.** When the user asks "teach me" or "study and teach md", produce a structured manual: provenance/trust table → shared epistemics limits → per-item read order with change signals and failure modes → cross-item synthesis table → checklist → falsifiers → open verification items. This format survived user review; reuse it.
- **Keenable MCP tools vs HTTP API.** In sessions started after the plugin install, use `mcp__keenable__search_web_pages` and `mcp__keenable__fetch_page_content`. In older sessions, call the HTTP API (`POST /v1/search/public` with `X-Keenable-Title` header). Both are valid; do not claim one is broken because the other was used.
- **Same model, different APIs, different behavior.** A router route may resolve to the same base model on different backends and answer or refuse differently from that model's native API — policy differences live in gateway prompts and filters, not only weights. Read the resolved-model header before comparing two paths, and never infer one API's content policy from another's.
- **Router price is not visible locally.** Router rows can show `cost_status=unknown`, `estimated_cost_usd=0.0`; a $0 row is not a free call. Point the user at the vendor dashboard rather than quoting the local estimate.
- **OpenRouter `:online` / web plugin are deprecated** — use the `openrouter:web_search` server tool instead; don't code against the plugin.
