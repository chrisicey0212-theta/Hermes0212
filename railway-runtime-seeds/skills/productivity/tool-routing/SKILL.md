---
name: tool-routing
description: Use when choosing tools. Full inventory + routing rules.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [tools, routing, mcp, inventory]
    related_skills: [hermes-agent, parallel-general-research, coding-agent-discipline]
---

# Tool Routing — inventory and when to use

## When to Use
Load when deciding which tool or server handles a task, when the user asks what tools exist, or before adding a new MCP server.

## Always-loaded built-ins
- **terminal**: shell, git, system state, live API probes. Interactive wizards: `background=true, pty=true`, drive with process_manage. Bounded background jobs: `notify=true`.
- **read_file / search_files / write_file / patch**: file work; preferred over cat/grep/find/sed/echo heredocs.
- **execute_code**: 3+ tool calls with logic/loops, arithmetic, parsing large outputs. Persistent kernel — reuse state across calls. **Shape output before printing:** when enumerating a large structure (locale catalog, schema list, log set, repo file table) print counts + a filtered top-N sample, never the whole dump — one unfiltered catalog dump is tens of KB and spends the context the actual task needs. Aggregate in the kernel, print only what you will act on. **Never inventory a large tree with `os.walk` inside `execute_code`** — recursing `/data/.hermes` (session dumps, package caches, bundled chromium, installs) blows the 300s cell limit and loses the kernel state. Run ripgrep through `search_files(pattern, output_mode="count", path=<store root>)` per store instead: seconds, and it already skips `.git`/`node_modules`/build trees.
- **web_search / web_extract**: default general web. Backend is **Keenable** since Dec 3 (keyed, metered — ask before bulk crawls); Parallel MCP is the separate paid research engine. Blocked page → skill blocked-page-recovery. A multi-URL `web_extract` call returns content for the FIRST url only — send one URL per call when every page matters. AlphaAI is the financial/news-first feed; `alphai_macro` returns live macro/geopolitics stories — poll it, don't assume empty.
- **vision_analyze**: every image the user references; `region` crop for small text.
- **delegate_task**: parallel or reasoning-heavy subtasks; option editor/planner/deep/frontier → skill hermes-model-routing. Children see no conversation context — pass everything in `context`.
- **clarify**: user decisions; choices render as tappable Telegram buttons.
- **memory**: cross-session facts only; router-style pointers, detail lives in skills.
- **skills_list / skill_view / skill_manage**: load before matching work; record lessons after.
- **tool_search / tool_describe / tool_call**: deferred tools + MCP catalog. One keyword query per capability; describe before call. tool_search itself cannot be invoked through tool_call.

## Deferred (load on demand via tool_search)
- **process_manage**: poll/log/wait/write/submit/kill background terminal jobs.
- **cronjob_manage**: scheduled/recurring tasks with delivery targets.
- **session_search**: recall past conversations.
- **todo_list**: multi-step task tracking.
- **text_to_speech**: audio replies.
- **manage_connections**: hosted app connectors (Gmail/Calendar/Notion…) — not set up for this user.

## MCP servers (call via tool_call after tool_describe)
- **parallel** (11): web_search, web_fetch, web_research (deep multi-source research), web_decisions, image_search, verticals. Keyed; per-call cost in `_meta["parallel/usage"]`.
- **alphai** (26): FIRST stop for US/financial news — ticker_news, earnings, insider clusters, radar, stories. alphai_macro returns live macro stories (verified 2026-12-10); poll, don't assume empty. Verify claims afterwards.
- **keenable** (7): keyless search/fetch fallback; keyed endpoints metered — ask before bulk.
- **github** (18): API-level issues/PRs/code search/repos. Working-tree edits: gh CLI + git in terminal; every change gets branch + PR.
- **deepwiki** (7): Q&A over public GitHub repo wikis.
- **railway** (113): hosting infra — deployments, logs, variables, domains, databases. Confirm before destructive ops.
- **firecrawl** (38 discovered, 9 whitelisted): search, scrape, map, crawl, check_crawl_status, parse, agent, agent_status, credit_usage. Use for JS-heavy pages, structured extraction, whole-site mapping/crawls. Credits metered — check firecrawl_credit_usage before bulk jobs.

## Verify Keenable attachment (keyed deployment)

Before answering whether Keenable is attached or free, verify all four layers:

1. `grep -q '^KEENABLE_API_KEY=' <profile>/.env` — key present or absent.
2. Inspect `config.yaml` → `mcp_servers` for a Keenable entry with `X-API-Key`.
3. `plugins.keenable-plugin` must be enabled.
4. `mcp__keenable__get_billing` returns balance and per-call price (search $0.004, fetch $0.004).

Pitfall: a keyed deployment is metered per call — never describe Keenable as a "free auto-link" or "free plan." Check the billing balance before bulk searches; each call draws from the prepaid balance.

Report: key present ✓/✗, MCP enabled ✓/✗, plugin enabled ✓/✗, backend set ✓/✗, balance + per-call price.

## Routing rules
- **A standing rule you already hold but did not apply is a ROUTING failure, not missing knowledge.** When Chris reports that a documented rule was ignored again, do not write another note — fix the trigger. Before starting multi-step technical work, name the class of task out loud and load its owning skill first (research → parallel-general-research; code/compute/verify → qwencloud-responses-tools; deploy/PR/merge → coding-agent-discipline + hermes-railway-deploy-verify; data → data-analysis-discipline). Consult Honcho for what was already settled on that class before inventing an approach: re-deriving a method the library already holds is the recurring fault here, and restating the rule in a second place makes it worse, not better.
- General research → skill parallel-general-research; **run both retrieval planes by default** (Keenable local `web_search` + Qwen Responses `search` via skill qwencloud-responses-tools), merge corroborated stories as the spine, verify each Qwen-exclusive with one local search, attach local URLs; tone per user-taste-profile.
- US/financial news → AlphaAI first, then verify with web sources.
- Data analysis / live data reads → skill data-analysis-discipline (verify scope, raw-before-derived, independent cross-check, journal); computation via code tools.
- Scrape one known URL: static → web_extract; JS-heavy → firecrawl_scrape; blocked → blocked-page-recovery.
- Coding → skill coding-agent-discipline (repo context, branch + PR); GitHub metadata → github MCP; repo-docs questions → deepwiki.
- **Code work runs SERVER-SIDE (Chris's standing rule, stated repeatedly):** any task needing computation, parsing, enumeration or verification runs on QwenCloud's server-side `code_interpreter` + web fetching via the Responses API — skill qwencloud-responses-tools. **Heavy code work local is forbidden**: no local `execute_code` analysis loops, no local pytest gates, no local coding subagent doing the analysis. Local tools are glue only — reading repo files to build the inline payload, git/PR side effects, launching the sender. Repo edits still go through branch + PR (coding-agent-discipline), but the reasoning/verification belongs in the sandbox. Never answer a code/computation task from mental math alone.
- Hermes itself → skill hermes-agent (+ its references).
- New MCP server: `hermes mcp add` (CLI, never hand-edit config.yaml). Prefer key auth when a key exists (seed `MCP_<NAME>_API_KEY` in .env); OAuth only when no key. Whitelist `tools.include` at add time — every enabled tool's schema costs context on every turn. Live session needs `/reload-mcp` from the user or a new session before the tools appear.

## Firecrawl specifics
- Key-auth endpoint: `https://mcp.firecrawl.dev/v2/mcp` (Authorization: Bearer). OAuth endpoint `/v2/mcp-oauth` needs browser sign-in — unnecessary when FIRECRAWL_API_KEY exists.
- .env: FIRECRAWL_API_KEY also seeded as MCP_FIRECRAWL_API_KEY (CLI expects `MCP_<NAME>_API_KEY`).
- REST fallback (works without MCP reload): POST `https://api.firecrawl.dev/v2/search` and `/v2/scrape` with Bearer key.
- Headless OAuth (any server): redirect targets 127.0.0.1:<port> on the container, so the user's browser shows a failed page — have them paste the full redirect URL back, feed it via process_manage submit.
