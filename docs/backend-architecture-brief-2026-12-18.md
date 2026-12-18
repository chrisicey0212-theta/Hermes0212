# Hermes deployment — backend architecture brief (for external review)

**Date:** 2026-12-18 (HKT) · **Owner:** Chris · **Prepared by:** Hermes Agent (the system itself)

**Purpose.** An independent reviewer (Perplexity Deep Research) is asked to critique the backend
architecture, the self-hosted footprint, the MCP surface, and the routing logic of a single-user
personal research agent — and to suggest improvements. Everything below is the live state as
measured on 2026-12-18; no proposals are mixed into facts.

**Live state files.** Byte-identical copies of the real files this brief describes are in
[`docs/live-state-2026-12-18/`](live-state-2026-12-18/): `config.yaml` (model routing, MCP server
table, memory and platform settings), `SOUL.md`, `MEMORY.md`, `USER.md`, and `cron-jobs.json`
(the six scheduled jobs), with a `SHA256SUMS` file. Read those to verify any claim below.

**What the system is.** A single-user, Telegram-first AI research assistant ("Hermes Agent", an
open-source agent framework with a private operator fork). Its job is to search, verify and
organise information with citations; coding and data analysis are instrumental to that job. It
runs on one OVH VPS, with the memory, indexing and search infrastructure described below mostly
self-hosted inside the same Docker host.

---

## 1. Host and topology

- **Host:** one OVH VPS (`vps-e6603172`, Ubuntu 24.04), **4 vCPU, 7.7 GiB RAM, 72 GB disk (55 GB
  used / 18 GB free, 76%)**, no GPU. Docker 29.x.
- **Containers (3, all on the default Docker bridge, 172.17.0.0/16):**

| Container | Image | Role | Published port | Restart |
|---|---|---|---|---|
| `hermes` | `hermes:v1` (6.0 GB) | the agent gateway / cron host; data volume `/srv/hermes/data → /data` | `127.0.0.1:8642` → gateway | unless-stopped (mem limit ~7 GB) |
| `hindsight-pg` | `pgvector/pgvector:pg16` | PostgreSQL 16 + pgvector, the Hindsight database | `172.17.0.1:5432` | — |
| `searxng` | `searxng/searxng:latest` (408 MB) | self-hosted search fallback (new, not wired) | `172.17.0.1:8888` | unless-stopped |

- **Loopback-only ingress:** the gateway is bound to the host's loopback (Telegram long-poll is the
  only user channel; no public HTTPS endpoint, no domain, no reverse proxy).
- **Host cron (CRON):**
  - every minute: `auto-pull.sh` (git pull of `main` → rebuild + redeploy when main moved)
  - every minute: `hindsight_watchdog.sh` (docker exec; restarts the Hindsight daemon if down)
  - hourly: `honcho_mirror.py` (mirrors new chat messages to the Honcho cloud workspace for a
    side-by-side evaluation; Honcho is **not** an active memory provider)
  - 03:30 UTC: daily incremental backup to Cloudflare R2
- **Firewall:** ufw active, default INPUT drop. One rule added: `172.17.0.0/16 → 172.17.0.1:8888`
  (SearXNG). Docker-published ports are bound to the bridge IP only, never `0.0.0.0`.
- **Backups:** content-addressed dedupe snapshots on Cloudflare R2 (bucket `hermes`): one base
  snapshot plus daily incremental delta packs (pure-stdlib SigV4, sqlite online-backup API for
  `state.db`, re-download + hash verification of every pack). First full pack was 711 MB.
- **Deployment:** merging to `main` in the private fork triggers auto-pull → Docker rebuild (~10
  min) → container restart; boot seed-sync re-applies repo-seeded skills.

---

## 2. Agent runtime

- **Version:** Hermes Agent **v1.0.6+main.bfc3c81c** (2026.9.24), upstream `NousResearch/hermes-agent`.
  Install tree `/opt/hermes/repo`; running in Docker; fork `chrisicey0212-theta/Hermes0212` (private)
  carries the operator overlay (seed skills, SOUL, seeds, runtime tweaks).
- **Interaction:** Telegram DM (gateway long-poll); mobile-first. Webapp auth bridge is merged but
  not enabled. Other platform plugins (weixin, qqbot, mobile-app-connector) are installed but not
  the active surface.
- **Plugins enabled (11):** advanced-delegation 1.2.0, duty-board 0.4.0, google 1.0.2,
  hermes-mobile-app-connector 2.0.3, hindsight 2.0.0 (pinned `vectorize-io/hindsight@0aca9f80`),
  keenable-plugin 1.0.0, plan-mode 1.7.0, qqbot 2.0.1, telegram_dashboard_probe 1.1.2,
  tool-result-slim 0.1.0 (owner-built: compresses oversized tool results), weixin 2.0.2.
- **Skills:** **106 skills in 18 categories** (research 21, software-development 19, productivity
  15, qwencloud 13, creative 10, autonomous-ai-agents 9, devops 4, apple 4, media 3, email 2, and 1
  in each of web / social-media / runpod-ops / note-taking / home-router-parental-control /
  bible-study-sources). Loaded on demand; only name+description are in the always-on system prompt.
  A semantic index (`hermes_skills`, see §3) can also retrieve them. Last routing test (2026-12-18):
  the intended skill appeared in the top 3 for 15/15 questions, first place 10/15.
- **Always-loaded prompt tier:** SOUL.md (7.3 KB), MEMORY.md (2,347 chars, cap 2,200 — about 150 over,
  pending tidy), USER.md (1,406 chars, cap 1,375). The tier is a *routing index*: it names when to
  load which skill, never the procedures themselves.

### 2.1 Model routing

All routes use **one vendor**: QwenCloud Token Plan (`token-plan.maas.qwencloudapi.com`,
OpenAI-compatible). `fallback_providers` has a single entry: `deepseek / deepseek-flash`.

| Seat | Model | Reasoning | Notes |
|---|---|---|---|
| **main** | deepseek-v4.1-flash-1214 | max | default chat / research |
| aux (compression, vision, title, review, MCP, approval, kanban, etc.) | deepseek-v4.1-flash-1017 | default | a few tasks use qwen3.8-flash: memory query rewrite, goal judge, TTS audio tags |
| delegation `flash` | deepseek-v4.1-flash-1214 | high | fan-out / split-data reads |
| delegation `editor` | deepseek-v4.1-flash-1017 | xhigh | code edits, tests |
| delegation `planner` | qwen4-max | default | plans / architecture |
| delegation `deep` | glm-5.4 | high | independent code review, hard reasoning |
| delegation `frontier` | qwen4-max | default | high-stakes synthesis / market reads |

- MoA (mixture-of-agents) is off. No Grok / Gemini / OpenRouter route; OpenRouter credentials exist
  only for read-only price lookups. No local LLM (no GPU).
- Standing policy: quality first; cost savings may not degrade answer quality.

---

## 3. Memory and retrieval stores (all on this host except Honcho)

**Three permanent layers, plus session history:**

1. **Always-loaded files** — SOUL / MEMORY / USER (~15 KB total, every prompt). Facts, preferences,
   routing rules. The permanent top rule is never to be removed by consolidation.
2. **Hindsight — long-term conversational memory (self-hosted)**
   - Daemon: `uvx hindsight-api@1.3.2`, `--idle-timeout 0`, `127.0.0.1:9177` (inside the `hermes`
     container), `/health` healthy, `/v1/version` 1.3.2.
   - Database: PostgreSQL 16 + pgvector container `hindsight-pg`, `172.17.0.3:5432`, data
     `/data/hindsight-pg`, published to the docker bridge (`172.17.0.1:5432`).
   - Bank: `hermes`; mode `local_external`; config `/data/.hermes/hindsight/config.json`:
     `llm_provider openai_compatible`, `llm_model deepseek-v4.1-flash-1214` (same QwenCloud
     endpoint), `timeout 120`, `recall_budget mid`, `reflect_budget low`, `memory_mode hybrid`,
     `auto_recall true`, `auto_retain true`, `recall_min_scores {"reranker": 0.25}`.
   - Plugin: `hindsight` 2.0.0, pinned at upstream commit `0aca9f80`; **one local patch**:
     `_PREFETCH_JOIN_SECONDS = 7.5` (upstream 3.0) because a local reranker recall was measured
     around ~9.9 s while Hermes' outer cap is 8 s. Upstream `main` has ~10 further commits at the
     same release tag (unreleased fixes: session dating, reranker failover, gateway bank
     selection, retain filtering). Not auto-installed; reported as a note.
   - Watchdog: host cron every minute restarts the daemon if the port answers nothing.
   - Also present: a cloud shadow script (`hindsight_shadow.py`) targeting api.hindsight.ai, not
     scheduled.
3. **Chroma — semantic index over static artefacts (self-hosted, local, no network port)**
   - `chroma-mcp` 0.2.6 / chromadb 1.5.9, stdio, persistent store
     `/data/.hermes/vector-store/chroma`. Wrapper `chroma-wrapper.py` strips `PYTHONPATH`
     (the agent runtime is Python 3.14; the Chroma child is pinned 3.12 with pydantic<2.12) and
     answers the MCP `server/discover` probe with -32601.
   - Collections: `hermes_skills` **106**, `hermes_tool_routing` **29**, `hermes_files` **16**,
     `hermes_routing_audit` **7** (append-only routing-test log, not drift-managed).
   - Drift watchdog `chroma_index_drift.py` every 12 h: re-derives `hermes_skills` docs from
     SKILL.md frontmatter (name + description), compares with Chroma, auto-repairs; also checks
     `hermes_tool_routing` vs `hermes mcp list` and `hermes_files` vs `knowledge/manifest.json`.
     Rebuild path: `reindex_skills.py`.
4. **session_search** — raw history in `state.db` (SQLite, ~456 MB); verbatim transcript retrieval.
5. **Honcho** — plugin installed but **disabled**; hourly mirror only, for a future side-by-side
   evaluation. `HONCHO_API_KEY` in env. Not read by the agent.
6. **knowledge/** — local files (manifest indexed into `hermes_files`).

**Daily housekeeping — the `memory-consolidation` cron (06:00 HKT, skill of the same name).**
Eleven steps: read log → **substrate check** → replay recent sessions → verify + salience →
retrieval test → promote (skill patch / memory batch) → dedupe → prune-with-regression +
Chroma freshness → schedule next reviews → log → report. Continuity across runs is on
(`context_from: self`, `catch_up: true`); bounded by a ~3-minute window.

**New (2026-12-18) — `substrate_check.py` (≈10 s, JSON):** Hindsight `/health` + `/v1/version` +
a live recall smoke on bank `hermes` (40 results); Chroma collection counts + drift rc + a live
query smoke ("VPS disk space check and restart host" must rank `hermes-ovh-vps-host-ops` top-3);
`memory.provider == hindsight`; `plugins.auto_apply == false`; and version lags against official
releases for Hermes, hindsight-api, the pinned hindsight plugin, chroma-mcp and chromadb.
`alerts` are fixed in the same run; `absorb_triggers` starts the plan-first upgrade path (§5).

---

## 4. Web search, extract, and the MCP surface

- **Hermes native web tools** (`web_search`, `web_extract`) → **Keenable** for both
  (`web.search_backend: keenable`, `web.extract_backend: keenable`).
- **MCP servers: 27 enabled.** 23 are remote HTTPS SaaS endpoints; 4 are local stdio process
  servers (`chroma`, `philosophy`, `semantic-scholar`, `mirrornotes`).

| Group | Servers |
|---|---|
| Search / research | `keenable`, `firecrawl`, `tavily`, `parallel`, `deepwiki`, `semantic-scholar`, `consensus`, `philosophy` |
| Reference / knowledge | `wikipedia`, `wikidata`, `gutenberg`, `openlibrary`, `getbible`, `scriptura` |
| Finance | `alphai` (ticker-linked news / metrics) |
| Dev / infra | `github`, `railway`, `vercel` |
| Wellness / self-help | `cbt-thought-record`, `genmeditation`, `zovo-big-five`, `careops-maeumi`, `wellbeing-check`, `thc-open-mindfulness`, `vayu-breathing`, `mirrornotes` |
| Index | `chroma` |

- **Search routing policy** (the `tool-routing` skill, "one owner per job"):
  - general news / search → **Keenable**; market → **AlphaAI + Keenable** (the only sanctioned
    two-engine pair); deep research → Keenable layers first, Parallel only when the user asks;
    known URL → `web_extract` → Keenable fetch → Qwen extractor → Firecrawl; blocked pages →
    Firecrawl stealth/enhanced; papers → Semantic Scholar / Consensus / arXiv; scripture →
    GetBible / Scriptura; Reddit → Keenable fetch (Firecrawl refuses it).
  - **Escalation ladder** (never skip a rung): Keenable search → Keenable fetch → Qwen extractor
    → Firecrawl basic → Firecrawl stealth/enhanced. Each rung is used only after the previous one
    returned nothing usable.
  - **Hard exclusions:** no two paid search engines on one query (except market); no Firecrawl for
    discovery (2 credits per 10 results vs Keenable's cost); Tavily only as a blocked-page fallback
    or on request; Parallel / deep-research only on request; no Google tooling.
  - **Keyless free-tier ring:** when no credentials are set, requests round-robin across Exa /
    Parallel / Firecrawl / Keenable's public free tiers; a failed keyed call gets a one-shot keyless
    rescue (non-sticky).
  - **Extract / recovery:** `blocked-page-recovery` skill for 403/429/paywall/WAF cases; Firecrawl
    is the renderer/crawler/parse backend.
- **`tool-result-slim` plugin** trims oversized tool results before they enter context (quality
  preserving; built and tested 15/15).
- **New: self-hosted SearXNG (2026-12-18, not yet wired).** `searxng/searxng:latest` container on
  `172.17.0.1:8888`, JSON API `GET /search?q=…&format=json` (~1.2 s, 35–42 raw results/query).
  Working engines from this IP: **google cse, yandex, yahoo**; google and duckduckgo answer 403,
  qwant 403, bing returns 0, brave returns hits but with broken redirect URLs. Default config had
  only duckduckgo + google cse enabled; yandex/yahoo were added explicitly. Sample comparison
  against Keenable on the same queries: Keenable returned 8 results per query with long dated
  snippets; SearXNG returned 42 and 35 raw hits with ~190-char snippets and almost no dates. Same
  core sources in both. Hermes **has no multi-provider search fallback chain** — selecting searxng
  would replace keenable; so it is left hosted but unused.

---

## 5. Routing logic — how a request moves through the system

**Step 1 — capability routing (always-on, in SOUL).** Classify the request, then load the owning
skill; the skill is the authority, SOUL/memory are only indices.

- multi-step web search, fact-check, source comparison, citation-heavy research →
  `perplexity-style-research`
- general news, research reports, Chinese / Cantonese → `parallel-general-research` (plus the
  multi-step skill when depth is needed)
- tool / MCP / backend choice → `tool-routing`
- data analysis, live data, telemetry, multi-source verification → `data-analysis-discipline`
- repository / branch / PR / code review / deploy → `coding-agent-discipline`
- when the right skill is not obvious → query `hermes_skills` semantically or read the always-on
  skill index (descriptions are the retrieval surface).

**Step 2 — request class (request routing rule).** 1) general non-coding research (the main lane);
2) coding tasks (instrumental); 3) data analysis / live data (instrumental); 4) universal: every
change gets its own branch + PR; verify claims from other AI systems against live code, config,
history or production data before adopting.

**Step 3 — model seat.** main = deepseek-v4.1-flash-1214 at max reasoning for each turn; subagents
are pinned by seat (`editor`, `planner`, `deep`, `frontier`, `flash`); mechanical aux work goes to
1017; every seat is on the same QwenCloud vendor; fallback = deepseek-flash.

**Step 4 — tool / engine.** One owning engine per job class (`tool-routing`); cheap-first
escalation ladder (§4); excluded combinations are hard rules.

**Step 5 — memory.** Always-loaded files (SOUL/MEMORY/USER) are in every prompt → Hindsight
auto-recall injects relevant long-term memories before the turn (budget `mid`, reranker score
floor 0.25, prefetch join 7.5 s inside an 8 s outer cap; on a slow recall the block may simply be
absent on the first turn after a session switch) → Chroma is queried on demand for
skills/tools/docs → `session_search` only for verbatim history.

**Step 6 — web retrieval.** Native `web_search` (Keenable) is the default first try; native
`web_extract` (Keenable fetch) reads known URLs; Firecrawl handles JS/blocked/structured pages;
Parallel is the paid multi-hop synthesis engine used only when requested or when the free layers
are thin; SearXNG is not in the chain.

**Step 7 — reply.** Language, length, register and citation rules come from the user-taste profile
referenced by the loaded skill (English by default; Traditional Chinese only on request; never
Simplified). Every change request takes its own branch + PR.

```
Telegram DM ──► Hermes gateway (loopback 8642, docker `hermes`)
                  │
                  ├─ SOUL capability routing → load owning skill (106 skills)
                  ├─ Model: QwenCloud Token Plan (deepseek-v4.1-flash-1214, max)
                  ├─ Memory: always-on files → Hindsight (127.0.0.1:9177 → pg16 container)
                  │           → Chroma (stdio, local store) → session_search (state.db)
                  ├─ Web: web_search/extract → Keenable; Firecrawl escalation;
                  │        Parallel on request; SearXNG hosted but unused (172.17.0.1:8888)
                  └─ Cron: memory-consolidation 06:00 · chroma drift 12h ·
                           scrub 15m · orphan alert 6h · auto-pull + watchdog + R2 backup
```

---

## 6. Automation and lifecycle

| When | Job | What it does |
|---|---|---|
| every 15 min | `scrub-provider-trigger-strings` | privacy scrub of stored history strings (no-agent script) |
| every 6 h | `orphan-install-size-alert` | alerts if orphaned install dirs exceed 3 GiB |
| every 12 h | `chroma-index-drift` | 3-check deterministic drift; auto-repairs skills index |
| 06:00 daily | `memory-consolidation` | 11-step consolidation + substrate check + version watch |
| daily 05:00 | `daily-upstream-monitor` | **paused** since 2026-12-13 (upstream lag now checked by the substrate check) |
| once | `boot-resume-hook` | completed (advances queued tasks across a redeploy) |
| every minute | host: auto-pull / hindsight watchdog | deploy on main move / keep Hindsight alive |
| hourly | host: honcho mirror | side-by-side evaluation feed |
| 03:30 UTC | host: R2 incremental backup | dedupe delta pack + verify |

**Update policy (set 2026-12-18):** a daily check reports version lag against official releases for
Hermes, hindsight-api, the pinned hindsight plugin, chroma-mcp and chromadb. A lag of **≥2 released
sub-versions** triggers an auto-absorb, but only after a plan file is written first
(`/data/.hermes/plans/absorb-<component>-<date>.md`: upstream delta, our custom-backend touchpoints,
adaptation steps, tests, rollback). Commits behind upstream main at the same release are
information only and are not auto-installed. Deployment core (server.py, Dockerfile, start.sh,
dependency manifests, seeds) and brain changes (SOUL / MEMORY / USER, model routing, cron policy)
still require an explicit yes.

**Current version lag (2026-12-18):** Hermes 1.0.6 = latest stable; hindsight-api 1.3.2 = latest;
chroma-mcp 0.2.6 / chromadb 1.5.9 = latest. Note: hindsight plugin pin is 10 commits behind upstream
main at the same release 2.0.0.

---

## 7. Known constraints and weak points (please challenge these)

1. **Single point of failure / single vendor.** One VPS (no HA, no replica), one model vendor
   (QwenCloud Token Plan) for main, aux, delegation and the Hindsight consolidation LLM, with one
   fallback (deepseek/deepseek-flash). Disk 76% used (18 GB free). No GPU.
2. **Two memory systems in parallel** (Hindsight for conversational memory; Chroma for artefact
   retrieval) plus always-on files and session history. No quantitative evaluation of overlap or
   of whether a single store would serve both jobs.
3. **Hindsight latency/first-turn gap.** Local reranker recall was measured ~9.9 s; the code caps
   the prefetch join at 7.5 s (patch) inside an 8 s outer cap, so a slow recall is dropped for that
   turn. Plugin pinned to a commit 10 fixes behind main at the same release.
4. **Memory prompt tier is over its own cap** (MEMORY 2,347/2,200; USER 1,406/1,375) — pending a
   tidy that needs owner approval.
5. **Prompt weight of 27 MCP servers + 106 skills.** Every enabled tool schema rides in every API
   call; we have not measured the schema-token cost per server (the tool-result-slim plugin only
   compresses results, not schemas).
6. **SearXNG is a shallow fallback**: from this VPS IP google/duckduckgo/qwant answer 403, bing
   returns 0, brave returns unusable redirect links; only google cse, yandex, yahoo work. Not wired
   into Hermes, and Hermes has no automatic two-provider failover.
7. **Skill-description retrieval** is semantic only on description text; 106 descriptions, 18
   categories; latest routing test 15/15 top-3 / 10/15 rank-1 — decent but unverified on real task
   distribution.
8. **Ops coupling:** merging to `main` rebuilds/redeploys the whole container (~10 min) — docs-only
   merges cause a redeploy unless kept off `main`. Secrets live in `/data/.hermes/.env`; the host
   firewall is manual (one rule added for SearXNG). No external HTTPS surface.
9. **Observability:** only the daily substrate check, 12-hour drift watchdog, Hindsight watchdog and
   R2 backup verification. No metrics/tracing beyond Hermes logs and usage tables.
10. **Honcho drift:** SOUL still describes Honcho as one of the memory stores while its plugin is
    disabled (only the hourly mirror runs). Documentation vs reality mismatch.

---

## 8. Questions we want the reviewer to answer

1. **Architecture:** is the current split — always-on files + self-hosted Hindsight (pgvector) +
   self-hosted Chroma + session history — the right shape for a single-user agent? What would you
   merge, drop, or re-layer? Would a single store (e.g. Hindsight-only, or Chroma-only) be better,
   and what would be lost?
2. **Model routing:** is the seat map sensible (main flash-1214 max; aux 1017; planner/frontier
   qwen4-max; deep glm-5.4; editor 1017 xhigh), especially on cost vs quality and on single-vendor
   risk? Should fallback be a real second vendor rather than one deepseek-flash entry?
3. **MCP surface:** 27 enabled MCP servers (23 remote, 4 local) — is that justified? What would you
   retire, merge, or move behind a command/CLI? How would you measure schema/prompt overhead before
   and after?
4. **Hindsight tuning:** recall budget `mid`, reranker floor 0.25, prefetch join 7.5 s vs 8 s outer
   cap, local reranker latency — what settings would you change for reliability and first-turn
   recall? Is a local reranker the right choice on 4 vCPU?
5. **Chroma index design:** indexing only name+description for skills vs full text; `hermes_skills`
   106 docs — is a vector index the right retrieval method at this size, or is a leaner lexical /
   keyword router better? What would make the drift watchdog trustworthy?
6. **Update policy:** auto-absorb at ≥2 released sub-versions with a mandatory plan file — sound?
   How should the fork handle upstream commits that sit between releases (e.g. the 10 plugin
   commits)? Should the plugin pin track main with a weekly canary?
7. **Search stack:** Keenable-primary + Firecrawl escalation + Parallel-on-request + host-native
   extract — anything to change? Should the new SearXNG host be wired as a fallback (and how, given
   the blocked engines)? Would a self-hosted SearXNG with a Google CSE key be worth it?
8. **Resilience and backup:** one VPS, R2 base + daily incremental, encrypted? — what RTO/RPO would
   you set, what restore tests and off-host copies would you add?
9. **Observability:** what metrics or evals would you add for a self-hosted memory agent (recall
   quality, memory staleness, index drift, tool error rates, cost per answer) before trusting it
   long-term?
10. **Priority:** given "quality first, never trade answer quality for cost", what are the top 3
    changes you would make next, and what would you deliberately leave alone?

---

## 9. Constraints the reviewer should respect

- **Quality first.** Cost may be reduced only where answer quality is unchanged.
- **No Google tools / Google-hosted tooling** (owner's standing decision).
- **Self-hosted where practical** — no move to a managed memory SaaS; managed PaaS migration was
  already rejected (Railway was removed).
- **Single user, mobile-first** (Telegram).
- **Secrets never leave the host**; the architecture document deliberately contains none.
- Deployment core and "brain" changes (SOUL, MEMORY/USER, model routing, cron policy) require an
  explicit human yes; other improvements can be absorbed after a plan.
