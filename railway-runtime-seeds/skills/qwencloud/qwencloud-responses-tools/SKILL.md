---
name: qwencloud-responses-tools
description: "Use when a task needs API-side fetch/search or code run."
version: 1.0.0
author: Hermes (Chris's agent)
license: MIT
metadata:
  hermes:
    tags: [qwencloud, responses-api, web-search, code-interpreter, token-plan]
    related_skills: [qwencloud-guide-study, hermes-model-routing, tool-routing]
---

# QwenCloud Responses built-in tools (Token Plan, verified live 2026-12-07)

Server-side `web_search`, `web_extractor`, `code_interpreter` on
`https://token-plan.maas.qwencloudapi.com/compatible-mode/v1` via the **Responses API**
(`client.responses.create`), model `qwen4-max`. These run inside QwenCloud — no client
tool loop, no conflict with the main agent's function calling (separate request).

## When to Use (Chris, updated 2026-12-09)
- **Web fetching is ON by default for ALL tasks** — `search`/`fetch` modes are a default-on retrieval plane (alongside Hermes local web tools), not a fallback-only route. Token Plan credits are ample.
- **`code` mode (server-side `code_interpreter`) ONLY for code-related tasks** — real API-side sandbox execution for self-contained computation/code-execution questions, never mental math. Do not activate it for casual chat or non-code research.
- Server-side fetch when a task must stay inside one model call, or when Keenable fails on a page.

## Helper script (use this, don't hand-roll requests)

```
python3 scripts/qwen_responses.py search "question"
python3 scripts/qwen_responses.py fetch URL ["question"]
python3 scripts/qwen_responses.py code "task" [--search]
```
Options: `--model ID` (default qwen4-max), `--json`. Key is read at runtime from
`/data/.hermes/.env` (`CUSTOM_PROVIDER_API_KEY`); never print or hardcode it.

## Verified capability matrix (live probes override docs)

| Route | Result |
|---|---|
| Responses + web_search | WORKS — fresh results, `web_search_call` items in output |
| Responses + web_search + web_extractor | WORKS — reads the given URL (`web_extractor_call`) |
| Responses + web_extractor ALONE | 400 — extractor must be paired with web_search |
| Responses + code_interpreter | WORKS — `code_interpreter_call`, correct computed output |
| Responses + web_search + code_interpreter | WORKS in ONE call (built-ins combine; the exclusivity rule only blocks client function tools) |
| Chat Completions + enable_search/search_options | SILENTLY IGNORED on Token Plan host (both models, stream/non-stream, with/without tools; ~500 prompt tokens, no search_info, model answers from memory) |
| Chat + search_strategy agent_max on qwen4-max | 400 "does not support the 'agent' search strategy" |
| Regional host (ap-southeast-1.maas...) with sk-sp- key | 401 — Token Plan keys pair ONLY with token-plan.maas.qwencloudapi.com |
| Responses + `type:mcp` (server-side MCP) | SILENTLY DROPPED on Token Plan host — 6 probes (2 topics × 3 public no-auth servers incl. genuine SSE mcp.deepwiki.com/sse): status=completed but 0 mcp_call items, input_tokens ~108–115 (tool schemas never injected), model refuses citing no tools. No error returned. Server-side MCP is documented for the main platform only; unusable on Token Plan. Probe pattern: input_tokens ≈ prompt-only + zero tool items = silent drop, not model refusal. |

## Pitfalls

- **Reading helper `--json` output: `read_file` clips long lines**, so the single-line
  JSON `text` field shows a misleading `[truncated]` mid-sentence — that is the reader
  cutting the line, not the API truncating the answer. Parse with `execute_code` +
  `json.load` to get the full text.
- **Batched tool calls can serialize despite appearing parallel** — when benchmarking,
  time from artifact mtimes (`stat -c '%y'`), not the batch's own elapsed reports.
- **Use the OpenAI SDK, not raw urllib/httpx posts.** Raw HTTP posts with the same key,
  headers and body get 401 `Invalid API-key`; the SDK path works every time (edge quirk,
  undocumented). The helper uses the SDK.
- Set `store=False` on Responses calls — default `store=true` retains transcripts 30 days.
- Docs' chat-side `enable_search`/`enable_code_interpreter` guidance describes
  pay-as-you-go regional hosts; on Token Plan it does not fire. Don't add those flags to
  the main provider entry — no effect, and agent_max variants 400.
- Moderation is mandatory and non-configurable: a 400 `data_inspection_failed` /
  `ip_infringement_suspect` mid-call is non-retryable; degrade, don't loop retries.
- Billing: web_search $10/1k calls Singapore pay-as-you-go; extractor + code interpreter
  free (limited time) on payg. On Token Plan, built-in usage draws from the Credits quota
  (docs describe extra Credits-consuming model calls, not a separate USD per-call fee;
  numeric rate unpublished — console Model usage view, home.qwencloud.com/analytics/token-plan,
  is authoritative). Fetched/searched content also bills as input tokens. Function
  calling/MCP have no tool fee — schemas bill as input tokens.
- deepseek-v4.1-flash-1017: built-in tool support claimed in capability tables but no
  per-tool breakdown; qwen4-max is the verified model for this route.

## Server-side built-ins vs local-harness delegation — what actually ran

A task can be executed two ways; the evidence differs, so confirm which before claiming
what "the model did":

- **Server-side (Responses API):** a direct `client.responses.create(...)` with
  `tools=[{"type":"code_interpreter"},{"type":"web_search"},{"type":"web_extractor"}]`.
  Tools run on QwenCloud's servers; the output carries `code_interpreter_call` /
  `web_search_call` / `web_extractor_call` items. Use when one call must do
  code + fetch + reason and the answer should show real executed-tool transcripts.
- **Local-harness (delegated subagent):** a `delegate_task` child runs on the
  `chat_completions` harness with the local Hermes toolset (terminal, read_file,
  execute_code, hermes_tools.web_search). It has **none** of the Responses built-ins.

Verify which one produced an artifact — read, don't infer:
1. Grep the generator script for `tools=[` and `responses.create`. Present → server-side;
   absent → local harness.
2. Read the delegation transcript at
   `/data/.hermes/cache/delegation/live/<id>/task-0.log`. No `code_interpreter` /
   `web_extractor` / `responses.create` lines → the subagent used local tools only,
   whatever the task text implies.

Never state "code_interpreter ran" from the task description alone — a delegated subagent
assigned the same task leaves no `code_interpreter_call` items anywhere, and a local
`execute_code`/`terminal` run is not the server-side tool.

## Policy flag (surface to Chris, don't hide)

Token Plan **Individual** terms prohibit production automation, batch scripts and
scheduled background tasks; interactive use inside programming/agent tools is the
licensed scope. Cron-driven automation on an Individual plan is a compliance risk —
Team Edition or a regional pay-as-you-go key is the documented path for automation.

## When to use which fetch plane

Chris's standing default: **run BOTH planes on research tasks** — Hermes
`web_search`/`web_extract` (Keenable) AND this Responses route — then merge. Keenable is
the URL/citation backbone (per-call Credits, no token cost); the Responses route is a
second, independent story index. Single-plane use only when: `code` mode alone handles a
self-contained code task, a task must stay inside one model call, or Keenable fails on a
page.

### Both-planes A/B findings (live news test, 2026-12-09)

Chris's standing config: **both planes open by default** — Responses `search` AND
Keenable local search run on the same question, then merge. Rules from the test:

- **Never trust Qwen `search` alone as the factual record.** Same prompt, two runs →
  disjoint top-5s (only 3/5 stories stable across runs). Keenable search was identical
  across runs. Qwen's built-in fetch is non-deterministic in story selection.
- **Qwen's value is a second index, not a verifier.** Its exclusives proved real
  (4/4 verified via local search: Beirut blockades, Russia–Japan missile protest,
  Woolworths cyberattack, Zhuhai drones), but it twice missed major hard-wire stories
  (North Korea projectile launch, AfD's first state premiership) that local caught first.
- **Qwen output carries no URLs** — source names only (helper drops `url_citation`
  annotations). Local search supplies the citable links; never ship a Qwen-sourced
  claim without a local-found URL behind it.
- **Merge protocol:** run both → keep mutually corroborated stories as the spine →
  verify every Qwen-exclusive with one local search before including it → attach
  local URLs. ~10k Credits tokens + ~1s local ≈ stronger output than either alone.
- Qwen is also slower (~35s vs ~1s search / ~9s with page extract) and ranked-synthesis
  oriented; local is raw-material oriented. Plan latency accordingly.
