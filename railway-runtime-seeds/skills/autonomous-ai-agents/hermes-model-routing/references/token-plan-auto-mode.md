# `auto` mode on the token-plan QwenCloud endpoint (verified 2026-12-03)

Base `https://token-plan.maas.qwencloudapi.com/compatible-mode/v1`, key `CUSTOM_PROVIDER_API_KEY`. The `/models` catalog (22 ids) includes a router id **`auto`** (`owned_by: system`, no routing metadata).

## The gateway does not disclose the resolved model

- Chat Completions AND Responses API both echo `model: "auto"` in the response body.
- No resolved-model header (only `x-request-id`, `x-envoy-upstream-service-time`, `x-dashscope-*`). Responses `billing: null`, `metadata: {}`.
- Identity evidence comes from the router's INJECTED SYSTEM PROMPT, quoted inside the model's own reasoning trace: `"The system initial: You are Qwen3.8"` → auto currently resolves to the **Qwen3.8 family** (catalog has `qwen3.8-max` and `qwen3.8-flash`; exact variant not exposed). Self-report content also said "Qwen3.8". Treat as strong-but-not-authoritative: the API never confirms the variant.
- The same injected system prompt carries a STALE date (`2026-06-14` when the real date was 2026-12-03). Without search, auto answers from training data (its reasoning guessed a ~mid-2024 cutoff) and trusts that wrong date. Never rely on auto's date awareness without retrieval.

## Built-in search works on auto

- `enable_search: true` (+ `search_options: {enable_source: true}`) on Chat Completions triggers server-side retrieval: prompt_tokens jumped 86→828/1077 and same-week market data came back (Dec 2 index close, Dec 3 positioning). Same mechanism as qwen4-max (see qwencloud-builtin-web-search.md); search fees/snippet-token billing apply there too.
- Responses API also works with auto (`store` defaults true; GET `{base}/responses/{id}` re-reads).

## Billing (researched 2026-12-03)

- No published standalone `auto` rate; `www.qwencloud.com/models/auto` → 404. Token-Plan-only router id (absent from pay-as-you-go price tables).
- Official definition (EN+CN identical): "automatically matches the underlying model based on request content, balancing effectiveness and cost." Capabilities: **reasoning + text generation only — NO vision**. Listed under Qwen brand, Individual + Team.
- Credits per request = f(model unit price, input/cached/output tokens, thinking mode, tool calls). For auto the unit price is presumably the resolved model's (not stated explicitly; qwen4-max-preview→qwen4-max precedent shows deduction follows the routed model). Night discounts on auto-routed calls: **undocumented** — verify in console Model usage.
- Derived credits↔USD bridge from official qwen3.6-plus example (8,349 in→1.67cr; 573 out→0.69cr; 40,794 cached→0.82cr) vs International list $0.5/$3 per M: **1 credit ≈ $0.0025 list-value (400 credits ≈ $1)**, consistent across token types. qwen3.8-max ≈ 800/2400 credits per M in/out; qwen3.8-flash ≈ 60/188; qwen4-max ≈ 600/1800.
- International Individual tiers (official usage-quota example): Lite **$6/mo 20,000 credits**; Essential **$10/mo 45,000**; Standard 4× Lite (80K); Pro 10× (200K). New-user 50% off Lite/Essential (from $3). Credit Pack $15/20,000 (alibabacloud help). Lite credits ≈ 8× list-value.
- Built-in tools (enable_search) invoked through the model API **consume Credits**. Reasoning bills as output; auto can't cap thinking → reasoning-heavy calls burn output credits unpredictably (measured: truncated 4k-reasoning call ≈ 10.5 credits, empty content).
- Agent caveat: `tool_choice` is unsupported on auto — a FORCED `tool_choice` (structured output / force-a-tool) → HTTP 400. But Hermes's own agent loop OMITS `tool_choice` in the normal turn, so `hermes -z '...' -m auto --yolo` runs FULLY agentically — verified: it called the `terminal` tool and returned clean output. So auto IS usable for an agentic A/B against qwen4-max via the standard one-shot; only paths that force a tool break.

Sources: docs.qwencloud.com/token-plan/{personal/token-plan-personal-overview, team/token-plan-team-overview, token-plan-usage-quota}; platform.qianwenai.com/docs/token-plan/*; alibabacloud.com/help/zh/model-studio/token-plan-personal-overview.

## Pitfall: reasoning eats the whole token budget

- A reasoning model sits behind auto. With `max_tokens: 4000` on a search+synthesis task it spent ALL 4000 on reasoning (`reasoning_tokens: 4000`), returned `finish_reason: length` and EMPTY content — still billed. Use `max_tokens >= 16000` for anything non-trivial; a 35s call then finished cleanly (2566 reasoning + ~480 text tokens). Even 16000 is only a floor: a long design/synthesis prompt spent all 16000 tokens on reasoning (`reasoning_tokens: 16000`) and returned `finish_reason: length` with EMPTY content at exactly that cap — for heavy tasks use 32k–64k, and always gate on content presence + `finish_reason`, not HTTP 200 alone.
- `usage.completion_tokens_details` can report `text_tokens` equal to total completion tokens while `reasoning_tokens` is also large — dashscope accounting quirk; trust `reasoning_tokens` + content presence, not the sum.
