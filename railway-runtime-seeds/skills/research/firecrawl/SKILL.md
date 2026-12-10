---
name: firecrawl
description: Use when web work needs Firecrawl. Setup + path routing.
version: 1.1.0
author: Firecrawl (adapted for Hermes)
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [firecrawl, scraping, search, web, mcp, alexandria]
    related_skills: [tool-routing, parallel-general-research, blocked-page-recovery]
---

# Firecrawl

Firecrawl gives AI agents and apps fast, reliable web context: search, scraping, live-page interaction, document parsing, research/developer indexes, monitoring, and Alexandria's typed data providers. Choose the path that matches the work. Alexandria is included in any Firecrawl connection — no separate setup.

## When to Use

Load when a task needs Firecrawl search/scrape/crawl/interact/parse/monitor, Alexandria provider data, Firecrawl app integration, or Firecrawl setup/credentials. For general tool selection see skill tool-routing.

Forum scraping (verified Dec 2026): Chris authorizes Firecrawl for forum searches. HN threads scrape fine (basic proxy, ~1 credit). Reddit is NOT supported by firecrawl_scrape — both www.reddit.com and old.reddit.com return "site not supported"; use Keenable web_extract/fetch_page_content for Reddit threads instead (works, returns post + comments).

## Local setup (this host — verified working)

- MCP server `firecrawl` registered with **key auth** at `https://mcp.firecrawl.dev/v2/mcp` (no OAuth needed). 38 tools discovered; 9 whitelisted: search, scrape, map, crawl, check_crawl_status, parse, agent, agent_status, credit_usage. Re-enable others via `hermes mcp configure firecrawl`.
- Keys in `/data/.hermes/.env`: `FIRECRAWL_API_KEY` and `MCP_FIRECRAWL_API_KEY` (same value). Never copy keys into skill files or chat.
- Newly added MCP tools reach a live chat only after the user sends `/reload-mcp` or a new session starts.
- REST fallback verified: `POST https://api.firecrawl.dev/v2/search` and `/v2/scrape` with Bearer key from .env.
- Firecrawl CLI is NOT installed here; MCP tools and REST are the working paths. Install CLI only if the user asks.

## Install — order and scope

Set up ONE connection, in this order, reusing any working connection/CLI login. Keep installation within the scope the user requested (CLI-only, API-only, MCP-only).

1. **Connector/plugin** (ChatGPT/Codex, Claude, Grok Bot) → Path G; human completes sign-in and team selection.
2. **MCP server** (other harnesses) → reuse working connection; else OAuth via `https://mcp.firecrawl.dev/v2/mcp-oauth` ([guide](https://docs.firecrawl.dev/mcp-server/oauth)), human authorizes. On this host key auth is already done — reuse it. Confirm a search returns source URLs before marking ready.
3. **CLI + skills** → `npx -y firecrawl-cli@latest init --all --browser`; full flags, contents, and verification in `references/cli-install.md`. MCP auth does not authenticate the CLI.

Report readiness separately per connector/MCP/CLI; pending setup in one must not block others. Run verification yourself where tools exist; involve the human only for required authorization or platform controls.

## Choose Your Path

- Native connection in ChatGPT/Codex, Claude, Grok Bot → **Path G** (`references/path-g-connectors.md`)
- Web data or Alexandria data this session → **Path A** (`references/path-a-live-tools.md`)
- Firecrawl inside app code → **Path B** (`references/paths-b-c.md`)
- Finished deliverable from web data → **Path C** (`references/paths-b-c.md`)
- Several of the above → run the relevant paths in sequence
- Account/API key needed → **Path D** (`references/credentials-and-auth.md`)
- No installs → **Path E** REST (`references/rest-api.md`)
- No key and human can't sign up → **Path F** keyless fallback (`references/rest-api.md`)

## Path A: Live Web Tools (essentials)

Prefer the working Firecrawl MCP tools in the active harness; CLI when MCP is unavailable or lacks the capability. A denied operation or exhausted limits is NOT a reason to bypass the restriction via CLI.

Default flow:
1. search for discovery → 2. scrape once you have a URL → 3. interact only for clicks/forms/login → 4. parse for local files → 5. monitor when the request implies recurrence/notifications → 6. on failure run `firecrawl doctor <job-id>` instead of guessing.

CLI sub-skills (search/scrape/interact/agent/crawl/map/download/parse/monitor/research-index/developer-index/alexandria) and full Alexandria rules: `references/path-a-live-tools.md`.

Alexandria essentials: prefer a provider when the task needs the same fields across entities, exact figures/timestamps, provenance, or many records; use web results when they already answer. Discovery is free, execution billed at listed price. Check each `data.alexandria[]` result for errors, not just the outer success flag. `THIRD_PARTY_DATA_TERMS_REQUIRED` → an org admin must accept terms; give the human `requiresAction.url` (a data request does not authorize acceptance). Via MCP: `firecrawl_search` with `sources: ["alexandria"]`, `firecrawl_scrape` with alexandria body and no url. Docs: https://docs.firecrawl.dev/features/alexandria

## Path B: App integration (summary)

Code that runs inside the user's product after the session ends — distinct from Path A's session-time fetches. Uses `FIRECRAWL_API_KEY` from the project's .env + the language SDK. Fresh project: pick stack, install SDK, env vars, smoke test. Existing: inspect repo, integrate where APIs/secrets already live. Route the feature to /search, /scrape, /interact, /parse, /crawl, /map, /monitor, or research index; run one real request as smoke test. Build skills + details: `references/paths-b-c.md`. No key → Path D first.

## Path C: Repeatable deliverables (summary)

Finished artifacts (research brief, SEO audit, QA report, lead list, knowledge base, design clone) — not raw extraction, not product code. Start with umbrella `firecrawl-workflows` skill; confirm artifact, collect evidence via MCP/CLI, cite sources, parallelize independent units, synthesize, include "rerun inputs" block. Details: `references/paths-b-c.md`.

## Credentials (summary)

Already have `FIRECRAWL_API_KEY` → skip setup, pick a path. Four ways to get a key: dashboard/CLI browser auth (default, Path D), AgentID (AgentMail identity), WorkOS ID-JAG (supported platforms only, fetch https://www.firecrawl.dev/auth.md), Stripe Projects (`stripe projects add firecrawl/api` + `env --pull`). API 401 → Path D. Keyless refused (403/429 with signup_url / `KEYLESS_*`) → authenticate that surface, retry. Connector/plugin/MCP-OAuth needs no API key. Full flows: `references/credentials-and-auth.md`.

## Path E: REST, no installs (essentials)

Base URL `https://api.firecrawl.dev/v2`, header `Authorization: Bearer <key>`. Endpoints: /search, /scrape, /interact (+ /scrape/{scrapeId}/interact), /parse (multipart, ≤50 MB), /monitor (+ GET list/checks), /search/research/papers*, /search/developer, Alexandria via /search + /scrape, /support/ask for diagnosing failed calls. Full schemas/notes: `references/rest-api.md`; source of truth: https://docs.firecrawl.dev/api-reference/v2-introduction

## Path F: Keyless free tier (fallback)

Search, scrape, interact, parse, research index work without a key (rate-limited; some VPN/proxy networks refused). Crawl, map, monitor, extract, batch, agent, Alexandria need an account. Prefer getting a key (Path D) as soon as possible. Details: `references/rest-api.md`.

## Path G: Native connectors (summary)

Official listings: [ChatGPT/Codex](https://chatgpt.com/plugins?q=firecrawl), [Claude](https://claude.ai/directory/connectors/firecrawl), [Grok Bot](https://x.ai/bot/plugin/789). Human completes platform sign-in + Firecrawl authorization + team selection; then verify a search returns source URLs in that platform's session. Installing CLI skills or a coding-agent MCP server does NOT connect these accounts. Full steps and caveats: `references/path-g-connectors.md`.

## Session-specific auth

No keys are stored in this skill. On this host the key lives in `/data/.hermes/.env` as `FIRECRAWL_API_KEY` (and `MCP_FIRECRAWL_API_KEY`). Read it from there at runtime; never paste it into skill files, chat, or logs.
