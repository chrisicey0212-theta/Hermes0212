---
name: qwencloud-guide-study
description: "Use when QwenCloud API behavior or pricing is in question."
version: 1.2.0
author: Hermes (Chris's agent)
license: MIT
metadata:
  hermes:
    tags: [qwencloud, token-plan, responses-api, built-in-tools, pricing, harness]
    related_skills: [qwencloud-responses-tools, hermes-model-routing, tool-routing, qwencloud-ops-auth]
---

# QwenCloud Developer Guides — consolidated study

Full page-by-page digest with source links: `references/full-study.md` — **all 146/146 developer-guide pages fetched, 145 fully digested** (wan30-video partial — extractor cap, see Part G10; Part F index fully ✅). Batch 1 (2026-12-07 morning): 38 core pages read directly + live SDK probes (Parts A–E). Batch 2 (2026-12-07 ~07:51 UTC): remaining 108 pages read by 10 parallel deepseek-v4.1-flash-1017 subagents; per-page digests with source URLs in `references/batch2-reader-0.md` … `batch2-reader-9.md`; coverage verified programmatically (108/108 assigned URLs, 0 missing); cross-cutting synthesis in Part G. **Batch 1 reviewed by deepseek-v4.1-flash-1017 (25 comments, amended in v1.1.0); batch-2 material reviewed the same day (20 comments, amended in v1.2.0).** Reader outputs are subagent self-reports, subordinate to the Part A live-probe matrix — on any conflict, Part A wins.

## When to Use
- Deciding QwenCloud API behavior: thinking params, caching, batch, rate limits, streaming, multi-turn, moderation.
- Wiring server-side tools (web_search / web_extractor / code_interpreter / MCP) or checking what works on Token Plan vs pay-as-you-go.
- Pricing/retention/policy questions about the QwenCloud stack.

## Verified core facts (live probes beat docs; evidence in Part A)
1. **Token Plan built-ins fire ONLY via Responses API.** Chat-side `enable_search`/`search_options` are silently ignored on `token-plan.maas.qwencloudapi.com` (200 OK, no search context). Sending `search_strategy=agent_max` on qwen4-max chat → 400 "does not support the 'agent' search strategy".
2. **Responses built-ins combine freely**: web_search+code_interpreter in one call works; web_search+web_extractor works. `web_extractor` ALONE → 400 "must be executed with web_search".
3. **Client function tools + code_interpreter in one request = documented exclusion; built-ins + client function tools on Responses = UNTESTED.** Keep API-side execution on the separate Responses helper: skill `qwencloud-responses-tools`, `scripts/qwen_responses.py` (modes search|fetch|code; verified by probes A2/A10/A11). Minimal request shape: `client.responses.create(model="qwen4-max", input="...", tools=[{"type":"code_interpreter"}])` (add `{"type":"web_search"}` for search/fetch; web_extractor requires web_search alongside). The main FC loop stays untouched.
4. **Key/endpoint pairing**: `sk-sp-` → token-plan.maas.qwencloudapi.com (Singapore only); `sk-`/`sk-ws-` → {region}.maas.qwencloudapi.com. Cross-pairing → 401.
5. **Raw HTTP to token-plan host → 401 even with correct key/headers; the OpenAI SDK path authenticates.** Always use the SDK. *Environment-specific empirical finding (probe A9); mechanism unexplained — re-verify on SDK upgrade, region change, or new host.*
6. **qwen4-max thinking**: enable_thinking=true; reasoning_effort low/high/xhigh (max maps to xhigh); NEVER thinking_budget alongside reasoning_effort; use max_completion_tokens — **never send max_tokens on thinking requests** (docs contradict themselves: thinking page says max_tokens ∈ [1,32768], API reference gives 262,144; live behavior: max_tokens caps the thinking answer → empty content). preserve_thinking=true default → replay reasoning_content byte-identical in history. **Doc conflict:** the multi-turn page's general guidance says DROP reasoning_content from history — that is wrong for qwen4-max with preserve_thinking=true; the latest-model and cot-summary pages are the authoritative resolution. tool_choice auto/none only while thinking on.
7. **deepseek-v4.1-flash-1017**: always send enable_thinking EXPLICITLY (docs disagree on the V4-series default thinking state; third-party-models/deepseek page says thinking ON by default); reasoning_effort {low,high,max}, default **high** (`low` listed for the undated v4.1-flash alias — verify on -1017; aliases minimal→low, medium/xhigh→high, ultra→max); NO thinking_budget/preserve_thinking; max_tokens default 393,216; implicit cache only; no batch/fine-tuning; image input OK; Responses API in all 6 regions; max_completion_tokens only (a too-small cap is consumed by thinking → empty answer, observed live); flat 1.2M TPM account-wide (parallel subagents share it).
8. **Caching (qwen4-max)**: explicit only via cache_control ephemeral breakpoints — min 1024 tokens, max 4 breakpoints, 20-block lookback. **Chat path:** parallel tool results must merge into ONE role="tool" message or cache hits break. **Responses path:** uses function_call_output items, not role="tool" messages — the merge rule as stated applies to Chat only. SG: write-5m $1.875/M, write-1h $3/M, read $0.075/M vs input $1.50/M.
9. **Multi-turn**: Chat API stateless (resend history). Responses `previous_response_id` = response top-level id, 7-day expiry; Conversations API `conversation` param mutually exclusive with it (400); conversation messages expire 7d, object persists; system prompt via `instructions`. `store=false` disables transcript retention but previous_response_id still depends on 7-day server-side state — the helper stays stateless.
10. **Moderation mandatory/non-configurable**: 400 data_inspection_failed / ip_infringement_suspect → non-retryable, degrade.
11. **Retention**: Responses `store` defaults true → 30-day transcript retention (safety/data-security pages); set store=false. Token Plan retention window not separately documented — assume 30d. Payg inference logs retained ≥30d per Singapore compliance.
12. **Policy risk + guard**: Token Plan Individual prohibits production automation/batch/scheduled background tasks. The other-tools client page scopes Token Plan keys (Individual AND Team) to "AI programming tools and OpenClaw-type agents" and explicitly bans custom application backends/automated scripts (suspension/key-ban risk). The explicit-cache page lists Hermes as a native client, but that is weaker evidence than the explicit ban and the ban page does not enumerate Hermes — the two pages conflict. Treat scheduled/backend/automation use as **prohibited pending clarification, on BOTH tiers** — not a gray zone. **Before adding ANY cron/scheduled QwenCloud call: do not schedule silently; escalate to Chris with the policy conflict; regional payg is the documented automation path.**
13. **Billing planes**: Hermes web_search/web_extract = Keenable (no Credits). QwenCloud built-ins on **Token Plan draw from the Credits quota** — docs describe extra Credits-consuming model calls, not a separate USD per-call fee; exact per-invocation rate UNPUBLISHED/UNVERIFIED → console Model usage view (home.qwencloud.com/analytics/token-plan) is authoritative. Payg list: web_search $10/1k SG, $0.573411/1k other regions; web_extractor free limited-time; code_interpreter temporarily free. Fetched/searched content ALSO bills as input tokens (one docs-page fetch probe = 65,298 input tokens).
14. **Batch API**: JSONL, one request per line, ≤24h results, 50% off (payg, Singapore+Beijing). **Batch availability on Token Plan is not documented — treat as unavailable.**

## Batch-2 additions (108 pages; details + sources in Part G)
- **Partial mode**: `partial: true` on a trailing assistant message → prefix continuation; qwen4-max **non-thinking mode only** (thinking mode rejects it); use to recover `finish_reason=length` (response = continuation only).
- **No GET /models reported** on either wire — client-guide evidence (CC Switch 404, DeepSeek Harness explicit), not confirmed in API reference → hardcode model catalogs.
- **Explicit cache**: Hermes named as native Anthropic-protocol client; min 1024 tokens, ≤4 markers; TTL 5 min (renewed on hit) or 1h; 5m create ~+25% / 1h create ~+100%, hit 10% of input (1h needs ~2 reuses to pay off); prefix must be append-only/byte-identical (tool JSON order/fields included); hits fail past the 20-content-block lookback; Qwen3.5+ message-level breakpoints only (pre-3.5 content-level); explicit ⊕ implicit mutually exclusive per request.
- **glm-5.3**: thinking-only (enable_thinking=false silently ignored), tool_stream defaults TRUE (incremental tool args); max_tokens must be int (bool true → 1). ZHIPU/GLM-5.3: separate marketplace offering, reasoning_effort default max, disabling thinking FAILS the request.
- **Beijing-only specialized models** (need cn-beijing key, NOT our SG Token Plan key): qwen-deep-research (DashScope-only, stream required), qwen-doc-turbo, tongyi-intent-detect-v3, image-erase-completion/instance-segmentation (free-trial); also qwen3.5-ocr, qwen3-vl-embedding, multimodal-embedding-v1, MiniMax-M2.5, kimi-k2.6, videoretalk, video-style-transform, wan2.2-s2v, voice-design (Part G7).
- **Media modalities**: mostly regional maas hosts, but Token Plan integration-overview documents TTS/ASR/realtime-voice ON token-plan.* (Part G8). Per-model Credits eligibility stated only for realtime-multimodal-speech and wan3.0-video — rest UNSTATED. Async media: X-DashScope-Async → poll /api/v1/tasks/{id} → URLs expire 24h. TTS realtime: only PCM+Segment delivers audio (Stream/Opus silent, no error); SDK-thread callbacks only.
- **Fine-tuning**: Qwen3.6-Flash only (SFT+LoRA), console-only, max_length 32768 silently discards longer samples; qwen4-max/deepseek-1017 NOT fine-tunable.
- **deepseek Responses built-ins**: documented (web_search/web_extractor/code_interpreter, all 6 regions) but UNTESTED by our probes — A1–A5 are qwen4-max.

## Known open issues
- vision_analyze 400 in this environment: root cause UNVERIFIED. A reader subagent blamed a placeholder env key, but main-thread probes authenticated fine on the same endpoint — diagnosis contradicted, never reproduced. See Part C vision annotation in the reference.
- Responses built-ins + client function tools in one request: UNTESTED (docs say exclusive for code_interpreter).
- Token Plan numeric Credits-per-invocation rates for built-ins: unpublished.

## Source index (top links; full 146-URL index in references/full-study.md Part F)
- https://docs.qwencloud.com/developer-guides/getting-started/introduction
- https://docs.qwencloud.com/developer-guides/getting-started/regions
- https://docs.qwencloud.com/developer-guides/getting-started/latest-model
- https://docs.qwencloud.com/developer-guides/getting-started/model-prices
- https://docs.qwencloud.com/developer-guides/tool-calling/web-search
- https://docs.qwencloud.com/developer-guides/tool-calling/web-scraping
- https://docs.qwencloud.com/developer-guides/tool-calling/code-interpreter
- https://docs.qwencloud.com/developer-guides/tool-calling/mcp
- https://docs.qwencloud.com/developer-guides/tool-calling/function-calling
- https://docs.qwencloud.com/developer-guides/text-generation/thinking
- https://docs.qwencloud.com/developer-guides/text-generation/cot-summary
- https://docs.qwencloud.com/developer-guides/text-generation/batch
- https://docs.qwencloud.com/developer-guides/run-and-scale/context-cache
- https://docs.qwencloud.com/developer-guides/run-and-scale/explicit-cache-qwen4
- https://docs.qwencloud.com/developer-guides/run-and-scale/multi-turn
- https://docs.qwencloud.com/developer-guides/run-and-scale/streaming
- https://docs.qwencloud.com/developer-guides/run-and-scale/connection-pooling
- https://docs.qwencloud.com/developer-guides/run-and-scale/safety
- https://docs.qwencloud.com/developer-guides/administration/rate-limits
- https://docs.qwencloud.com/developer-guides/security-compliance/data-security
- https://docs.qwencloud.com/token-plan/token-plan-permissions-and-usage.md
- https://docs.qwencloud.com/token-plan/best-practices/built-in-tools.md
- https://docs.qwencloud.com/llms.txt (complete page index)

## Pitfalls
- Docs describe pay-as-you-go regional behavior; Token Plan differs (chat-side flags inert, dedicated host). Never assume a doc feature fires on Token Plan without a probe.
- Reader subagent claims are self-reports: the earlier "env-var scope causes 401" story was WRONG (disproved by main-thread probes). Verify against live responses; Part D reader sections are subordinate to Part A.
- `usage.plugins.*.count` = intent detections, not necessarily billed invocations.
- **Chat-path code_interpreter requires `stream=True`** (code-interpreter doc, payg hosts); the Responses path used by the helper does not.
- web_extract batches of >1 URL return only the first page — one URL per call. *(Empirical: Hermes web_extract tool behavior observed this session, not a QwenCloud doc claim.)*
- max_completion_tokens too small on thinking models → thinking eats the budget, empty answer (observed live on deepseek-v4.1-flash-1017 at 16k and 40k caps with effort=high; size the cap for thinking + answer, or lower effort).
