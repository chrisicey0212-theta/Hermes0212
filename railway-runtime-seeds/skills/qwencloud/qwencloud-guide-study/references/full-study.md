# QwenCloud Developer Guides — Consolidated Study

**Compiled:** 2026-12-07 (Asia/Hong_Kong) · **Endpoint under test:** `https://token-plan.maas.qwencloudapi.com/compatible-mode/v1` (Token Plan, Singapore, key prefix `sk-sp-`) · **Models:** `qwen4-max` (main), `deepseek-v4.1-flash-1017` (aux/delegation)
**Method:** 6 parallel reader subagents (deepseek-v4.1-flash-1017) fetched pages via web_extract (one URL per call, full text); main agent ran live SDK probes against the Token Plan endpoint. Where live probes contradict docs, the probe result wins and both are recorded.
**Coverage:** all core agent-relevant sections studied (getting-started, administration, security-compliance, run-and-scale, text-generation core, tool-calling, vision, integrations) + discovered child pages + supplementary Token Plan pages. The full docs index (`llms.txt`) lists **146 developer-guide pages**; the remainder are modality/client-specific (image/video generation, speech, embeddings, specialized text models, IDE client guides) and are listed UNSTUDIED in the source index (Part F). Nothing is silently dropped.


## Part A — Live-verified capability matrix (Token Plan endpoint, 2026-12-07)

All probes used the OpenAI Python SDK (2.54.0) with `CUSTOM_PROVIDER_API_KEY` from `/data/.hermes/.env`. Evidence = actual HTTP responses.

| # | Probe | Result | Evidence |
|---|---|---|---|
| A1 | Responses `tools=[web_search]`, qwen4-max | **WORKS** | status=completed; output types reasoning/web_search_call×2/message; returned Dec 3–4 2026 news (Qwen4-35B-A3B release) |
| A2 | Responses `tools=[code_interpreter]` | **WORKS** | `code_interpreter_call`; 17⁴=83521 correct; usage 544/68/26/612 |
| A3 | Responses `web_extractor` ALONE | **400** | `InternalError.Algo.InvalidParameter: The web_extractor tool must be executed with web_search` |
| A4 | Responses `web_search`+`web_extractor` | **WORKS** | `web_extractor_call`; correctly summarized the getting-started introduction page |
| A5 | Responses `web_search`+`code_interpreter` in ONE call | **WORKS** | fetched live SPX 7,297.07 (Dec 7 2026), computed 2% = 145.9414 server-side |
| A6 | Chat Completions + `enable_search`/`search_options` (qwen4-max & deepseek-v4.1-flash-1017; stream/non-stream; with/without tools) | **SILENTLY IGNORED on Token Plan host** | 200 OK but prompt_tokens ≈485–673 (no search context injected), zero search markers, model self-reports it cannot browse |
| A7 | Chat + `search_strategy=agent_max` on qwen4-max | **400** | explicit "does not support the 'agent' search strategy" |
| A8 | Regional host `ap-southeast-1.maas.qwencloudapi.com` with sk-sp- key | **401 Invalid API-key** | documented key/region pairing rule |
| A9 | Raw urllib/httpx POST, same key+URL+body+headers as SDK | **401 every time; SDK 200 every time** | alternating T1–T5 test; spy-captured SDK request replayed byte-identical → 401. Edge/client-path quirk, undocumented. **Always use the SDK.** |
| A10 | Helper script `code` mode (sum of squares 1..50, sqrt) | **WORKS** | 42,925 → √ ≈ 207.1835 correct; usage 636/218/854 |
| A11 | Helper script `fetch` mode (intro page) | **WORKS** | correct DASHSCOPE_API_KEY + base URL answer; **usage in=65,298** — extractor content bills as input tokens, fetch calls can be token-heavy |

**Conclusions:**
1. Server-side built-ins on Token Plan fire ONLY via the **Responses API**. Chat-side `enable_search` is inert there (docs describe pay-as-you-go regional behavior).
2. Built-ins combine freely with each other; the documented "exclusive with function calling" rule blocks **client function tools** in the same request, not built-in↔built-in mixes.
3. The main agent loop (Chat Completions + function calling) is untouched: the Responses helper is a separate request.


## Part B — Cross-cutting rules (from reader digests, with sources)


### Getting-started reader
- **token_plan_vs_payg**:
  - **keys**: sk-sp- (Token Plan, Singapore, token-plan.maas.qwencloudapi.com) vs sk-/sk-ws- (pay-as-you-go, {region}.maas.qwencloudapi.com)
  - **isolation**: Keys and Base URLs must be used in matching pairs; a mismatch yields 401 Incorrect API key provided
  - **billing_unit**: Token Plan = Credits deducted from plan quota then Credit Packs, blocked (not auto-converted) when empty; pay-as-you-go = USD per token with optional 90-day free quota
  - **free_quota**: Free quota is pay-as-you-go only (Singapore only) and is never touched by sk-sp calls; it also excludes built-in tool fees, batch, fine-tuning, deployment
  - **built_in_tools**: On pay-as-you-go: separate per-1,000-call USD fees (web search $10 SG / $0.573 others; extractor and code interpreter free limited-time). On Token Plan: per-successful-invocation fees deducted from Credits, no USD line item.
  - **compliance**: Token Plan Individual forbids production automated services, batch scripts and scheduled background tasks — directly relevant to a cron-driven harness
- **why_sk_sp_401s**:
  - Pay-as-you-go Base URL used with an sk-sp key (or the reverse) — the single documented cause
  - Subscription expired or unsubscribed: the key is temporarily unavailable until renewal
  - Key copied incompletely or with whitespace; keys cannot be viewed again after creation
  - Wrong edition: Individual key used for a Team-only model returns 403 AccessDenied.Unpurchased, not 401, so a 401 is never an entitlement issue
  - Regional endpoint: Token Plan exists only in Singapore with no region ID in its domain, so pointing an sk-sp key at cn-beijing/eu-central-1/us-east-1 can never work
  - provider=anthropic with qwen4-max returns 400 (name rewriting), a separate failure mode
- **built_in_tool_vs_function_calling**: The capability tables (latest-model, text-generation-models) list function calling and each built-in tool as supported for qwen4-max and for deepseek-v4.1-flash-1017, but they are per-capability, not per-request: Token Plan docs state built-in tools auto-trigger only on the Responses API, and the known code-interpreter exclusivity with function calling applies on Chat Completions. VERIFIED conflict-free combinations (Part A): Responses built-in↔built-in mixes (A4 search+extractor, A5 search+code). UNTESTED: Responses built-ins + client function tools in one request (docs declare code_interpreter exclusive with function calling). DISPROVED on Token Plan: Chat Completions + enable_search-style search (A6 silent-ignore).
- **model_lineup_snapshot**:
  - **qwen4_max**: flagship, 1M ctx, 131,072 non-thinking output / 262,144 thinking+answer, thinking default high, SG $1.5/$4.5 per Mtok
  - **qwen3.8_max**: $2/$6, 1M free tokens
  - **qwen3.7_plus**: default balanced, $0.4/$1.6 under 256K with limited-time 20% off, 1M ctx
  - **qwen3.8_flash**: cheapest Qwen text, $0.15/$0.47, 1M free tokens
  - **deepseek_v4_1_flash_1017**: aux, peak $0.3/$1.2, off-peak $0.15/$0.6, 1M ctx, 384k shared output+thinking budget, function calling + built-in tools + structured output, NO free quota on the dated snapshot
  - **kimi_k3**: $3/$15, long-horizon coding
  - **glm_5_3**: $? on model-prices, 1M ctx, function calling but no built-in tools
  - **MiniMax_M2_5**: Beijing only, $0.304/$1.213
- **free_quota_exclusions**:
  - Batch calls
  - Built-in tool call fees (web search, image search)
  - Fine-tuning
  - Model deployment
  - Custom models
- **latency_signals**:
  - Individual Token Plan may queue during peak hours; Team Edition does not
  - Dynamic autoTPM in Singapore/Beijing means throughput floats with load
  - 429 resets within one minute; 502 is intermittent and should be retried
  - Switching console region does not change code — latency is governed solely by the endpoint region and, for Global scopes, by which node serves the request

### Administration/security reader
- **why_an_sk_sp_key_can_return_401**:
  - **documented_primary_cause**: Token Plan FAQ error table: `401 Incorrect API key provided` -> cause 'Used the general QwenCloud Base URL (ap-southeast-1.maas.qwencloudapi.com) by mistake' -> fix 'Use the Token Plan Base URL'.
  - **supporting_statements**:
    - api-keys: '***'
    - api-key reference FAQ: 'The two key types are not interchangeable - each key is bound to its own base URL. Do not use a Token Plan sk-sp- key against the pay-as-you-go endpoint, or vice versa.'
    - api-keys: *** pay-as-you-go key used against another region's endpoint 'returns an authentication error' - the same class of failure for region mismatch.
  - **other_documented_401_403_404_triggers**:
    - Key disabled, deleted, or reset in the console (reset invalidates the old key immediately; disabled keys reject all requests).
    - Key from a different workspace/region than the endpoint being called.
    - 403 AccessDenied.Unpurchased = model is Team-edition-only while calling with Individual.
    - 404 model_not_found = model ID not in the plan's supported list (case-sensitive).
    - Capability endpoints differ: image/video/audio models cannot be called through the text chat base URL at all (documented as 400, not 401).
  - **implication_for_our_stack**: With base_url = https://token-plan.maas.qwencloudapi.com/compatible-mode/v1 the endpoint pairing is correct, so a 401 on only some calls points to (a) a client/aux path still pointed at a regional `{region}.maas...` host, (b) a second key (pay-as-you-go `sk-ws-`/`sk-`) being sent to the Token Plan host, or (c) key state (reset/disabled/deleted). The docs describe no scope-level 401 for valid sk-sp keys on the Token Plan host.
  - **note**: The /api-reference/preparation/error-messages page as fetched contains no 401 section (only 400-family entries), so the FAQ table is the authoritative 401 mapping.
- **rate_limit_shape_for_a_chatty_harness**:
  - **main_model_qwen4_max_singapore**: 5M/10M/20M TPM dynamic tiers, RPM not the binding constraint
  - **aux_model_deepseek_v4_1_flash_1017**: flat 1.2M TPM at every tier, account+model scoped, shared by all workspaces/keys/subagents
  - **enforcement**: per-second (RPS=RPM/60, TPS=TPM/60) plus surge protection ('Request rate increased too quickly') that can 429 below nominal limits
  - **reset**: within one minute
  - **mitigations_documented**:
    - constant-rate scheduling
    - exponential backoff
    - request queue
    - backup-model fallback on 429
    - split batches
    - Batch API (Singapore/Beijing, not real-time-limited)
  - **token_plan_specifics**:
    - Plan rate limits 'cannot be increased'
    - 429 'Requests rate limit exceeded' = pacing, not quota
    - 429 'insufficient_quota: Your token-plan quota has been exhausted' = credits gone
    - recommended concurrency by tier: Lite 1-2, Essential 2-3, Standard 3-4, Pro 6-8 agents
    - Individual may queue at peak hours; Team uses multi-tenant isolation
- **token_plan_policy_caveats_for_automation**:
  - Token Plan Individual is for individual interactive development through officially designated tools; 'using the API key for production automated services, batch scripts, or scheduled background tasks is not allowed.' Directly relevant to cron-driven / always-on agent operation.
  - Individual is single-user; sharing an account or key among multiple people is prohibited. Team Edition is the multi-user path.
  - Individual and Team keys are not interchangeable; the plan is resolved from the key.
  - No self-serve downgrade; Individual cannot be unsubscribed, only not renewed.
- **workspace_and_headers**: No workspace HTTP header, query param, or body field exists in these pages. Workspace (and region) context is derived solely from the presented API key. Workspace IDs appear only in console/URLs/request-log JSON (`workspace_id`).

### Tool-calling/multimodal reader
- **can_builtin_tools_coexist_with_function_calling**: Not documented anywhere in this batch. What IS documented: all four server-side tools (web_search, web_extractor, code_interpreter, image search) exist only in the Responses API, while function calling is documented for Chat Completions (and MCP tool calling is noted for Responses on qwen4-max). No page states that a Responses request may mix {'type':'web_extractor'} with {'type':'function',...}, so coexistence must be treated as unverified and tested before adoption.
- **safe_way_to_get_fetching_every_turn**: Keep Chat Completions and treat fetching as a client-side tool (our existing web_extract) - the only documented-safe combination. Server-side web_extractor would require moving the loop to Responses, which also changes tool-call plumbing and must be re-validated for function calling.
- **document_understanding**: PDF understanding and vision are message content parts, not tools, so they are compatible with function calling today and need no agent-loop redesign.
- **monitoring_gap**: Analytics/alerts cover pay-as-you-go only and are Singapore-console-bound; Token Plan Credits/usage must be tracked in the Token Plan console, and request logs omit error codes/messages entirely.

### Main-agent additions (session-verified)
- **Key/endpoint pairing:** `sk-sp-` (Token Plan) → `token-plan.maas.qwencloudapi.com` ONLY; `sk-`/`sk-ws-` (pay-as-you-go) → `{region}.maas.qwencloudapi.com`. Cross-pairing = 401. Source: https://docs.qwencloud.com/developer-guides/getting-started/regions + https://docs.qwencloud.com/token-plan/token-plan-faq.md
- **Two fetch planes:** Hermes `web_search`/`web_extract` (Keenable backend, no per-call Credits) vs QwenCloud server-side built-ins — **Token Plan:** usage draws from the Credits quota; docs describe it as extra Credits-consuming model calls rather than a separate USD per-call fee (sources: https://docs.qwencloud.com/token-plan/best-practices/built-in-tools.md , https://docs.qwencloud.com/token-plan/personal/token-plan-personal-overview.md). Exact per-invocation Credits rate UNPUBLISHED/UNVERIFIED — console Model usage view (home.qwencloud.com/analytics/token-plan) is authoritative. **Payg list:** web_search $10/1k Singapore, $0.573411/1k other regions; web_extractor free limited-time; code_interpreter temporarily free. Fetched/searched content additionally bills as input tokens.
- **Moderation is mandatory and non-configurable** (400 `data_inspection_failed`, `ip_infringement_suspect`): non-retryable; degrade gracefully. Source: https://docs.qwencloud.com/developer-guides/run-and-scale/safety
- **Responses retention:** `store` defaults true → 30-day transcript retention; set `store=false`. `previous_response_id` expires in 7 days; Conversations API messages expire in 7 days (conversation object itself persists); `previous_response_id` and `conversation` are mutually exclusive (400). `store=false` disables transcript retention but `previous_response_id` still depends on 7-day server-side state. Token Plan retention window is not separately documented — assume 30d. Sources: https://docs.qwencloud.com/developer-guides/run-and-scale/multi-turn , https://docs.qwencloud.com/developer-guides/security-compliance/data-security
- **Token Plan Individual policy risk:** terms license interactive use in programming/agent tools; production automation, batch scripts and scheduled background tasks are prohibited. Cron-driven automation on Individual is a compliance risk; Team Edition or regional payg is the documented automation path. Sources: https://docs.qwencloud.com/token-plan/token-plan-permissions-and-usage.md , https://docs.qwencloud.com/token-plan/personal/token-plan-personal-overview.md


## Part C — Page-by-page digests


### C1. Getting started (6 pages + children)


### Build with QwenCloud
**Source:** https://docs.qwencloud.com/developer-guides/getting-started/introduction
- **purpose**: Landing page: first API call with any OpenAI SDK plus a capability directory linking to text, vision, image, video, speech, function calling, thinking, structured output.
- **facts**:
  - **quickstart_env_var**: DASHSCOPE_API_KEY
  - **quickstart_base_url**: https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1
  - **quickstart_model**: qwen4-max
  - **region_rule**: Examples use the Singapore Base URL and an API key created in Singapore. To call another region, use that region's Base URL and an API key created there. Switching the region in the console does not change your code.
  - **featured_models**:
    - qwen4-max (complex reasoning and coding)
    - qwen3.7-plus (balanced performance, speed, cost)
    - qwen3.8-flash (fast and cost-effective)
- **model_support**:
  - **qwen4-max**: yes — the default example model
  - **deepseek-v4.1-flash-1017**: not mentioned on this page
- **billing**: None. Links out to /getting-started/pricing and /resources/free-quota.
- **limits**: None stated here.
- **harness_relevance**: Confirms the OpenAI-compatible Chat Completions path (/compatible-mode/v1) and the hard rule that key and endpoint must be from the same region — the documented root of cross-region 401s.

### Latest model: Qwen4-Max
**Source:** https://docs.qwencloud.com/developer-guides/getting-started/latest-model
- **purpose**: Deep dive on qwen4-max: capabilities, context/output budgets, thinking defaults, explicit cache, CoT Summary, coding-tool usage.
- **facts**:
  - **model_id**: qwen4-max
  - **capabilities_all_supported**:
    - text generation
    - thinking
    - function calling
    - structured output
    - image understanding
    - video understanding
    - explicit cache (Qwen4)
    - CoT Summary
    - web search
    - PDF understanding
    - code interpreter
    - web scraping
    - text-to-image search
    - image-to-image search
    - MCP
  - **capabilities_not_supported**:
    - batch inference
  - **also_supported**:
    - streaming
    - parallel tool calls
    - prefix completion
    - implicit caching
  - **context_length**: 1000000
  - **max_output_non_thinking**: 131072
  - **max_input_non_thinking**: 991808
  - **max_input_thinking**: 983616
  - **max_thinking_plus_answer**: 262144
  - **default_thinking_budget**: 131072
  - **default_reasoning_effort**: high
  - **reasoning_effort_values**: low | high | xhigh (mappings: minimal->low, medium->high, max->xhigh; same across Chat Completions, Responses reasoning.effort, Anthropic output_config.effort)
  - **disable_thinking_chat_completions**: enable_thinking=false
  - **max_completion_tokens_covers**: thinking + final answer together
  - **preserve_thinking_default**: True
  - **sampling_defaults**:
    - **temperature**: 1.0 thinking / 0.7 non-thinking
    - **top_p**: 0.95 thinking / 0.8 non-thinking
    - **top_k**: 20
    - **repetition_penalty**: 1.0
    - **presence_penalty**: 0.0 thinking / 1.5 non-thinking
    - **logprobs**: False
  - **regions**:
    - Singapore (International)
    - China North 2 / Beijing
    - Global: Frankfurt, Hong Kong, Tokyo, US (Virginia)
  - **price_note**: Beijing and Global share the same prices; Singapore has separate prices.
  - **unsupported_commercially**:
    - fine-tuning
    - model deployment
  - **apis**:
    - Chat Completions
    - Responses
    - Anthropic Messages
    - DashScope
  - **endpoint_note**: Qwen4-Max uses the DashScope multimodal endpoint even for text-only input.
  - **explicit_cache**:
    - **ttls**:
      - 5m (default)
      - 1h
    - **apis**:
      - Chat Completions
      - Responses
      - Anthropic Messages
    - **not_supported**: DashScope does not support the new Qwen4 explicit cache
    - **reuse**: system prompts, tool definitions, reference documents; breakpoints manual or automatic
  - **deprecation**: qwen4-max-preview retired 2026-11-25 10:00 UTC+8; old ID still callable, auto-routed to qwen4-max and billed at standard qwen4-max rates.
- **model_support**:
  - **qwen4-max**: full — this page is about it
  - **deepseek-v4.1-flash-1017**: not mentioned
- **billing**: Tool fees and token prices deferred to Pricing and Rate limits pages. Pay-as-you-go Singapore calls get 1M free tokens, explicitly separate from Token Plan credits.
- **limits**: 1M context; 131,072 non-thinking output; 262,144 thinking+answer; 991,808 / 983,616 max input. Parallel tool calls supported.
- **harness_relevance**: Directly governs our main model: keep preserve_thinking=true and carry assistant reasoning across tool turns; max_completion_tokens caps thinking+answer so a 128k budget leaves little room for long tool-call transcripts; capability table lists function calling and code interpreter/each built-in tool as co-supported, but the table is per-capability, not proof of same-request combination.

### Model pricing
**Source:** https://docs.qwencloud.com/developer-guides/getting-started/model-prices
- **purpose**: Full per-model unit-price reference across text, image, video, audio, embeddings, reranking, with one tab per region.
- **facts**:
  - **currency**: USD, standard list prices
  - **structure**: one tab per region; Deployment scope column; free-quota column applies to Singapore only
  - **tiered_billing**: Rate depends on total input tokens in a single request and ALL tokens are billed at the matched tier (not split). K=1,000, M=1,000,000.
  - **qwen4_max_singapore**:
    - **input_per_mtok**: 1.5
    - **output_per_mtok**: 4.5
    - **range**: 0<Token<=1M
    - **free_quota**: 1,000,000 tokens
  - **qwen3_8_max**:
    - **input**: 2
    - **output**: 6
    - **free_quota**: 1M tokens
  - **qwen3_7_max**:
    - **input**: 2.5
    - **output**: 7.5
    - **free_quota**: No free quota (removed 2026-11-19)
  - **qwen3_7_plus**:
    - **input_0_256K**: 0.4
    - **output_0_256K**: 1.6
    - **limited_time**: 20% off listed originals
    - **input_256K_1M**: 1.2
    - **output_256K_1M**: 4.8
    - **free_quota**: 1M tokens
  - **qwen3_8_flash**:
    - **input**: 0.15
    - **output**: 0.47
    - **free_quota**: 1M tokens
  - **deepseek_v4_1_flash_1017**:
    - **scope**: International
    - **input_peak_per_mtok**: 0.3
    - **input_offpeak_per_mtok**: 0.15
    - **output_peak_per_mtok**: 1.2
    - **output_offpeak_per_mtok**: 0.6
    - **free_quota**: None
    - **note**: Context cache discount applies
  - **deepseek_v4_1_flash_alias**:
    - **prices**: same as -1017 (peak $0.3/$1.2, off-peak $0.15/$0.6)
    - **free_quota**: 1,000,000 tokens
  - **deepseek_peak_hours**: Peak 08:00-22:00 UTC+8; off-peak 22:00-08:00 UTC+8
  - **deepseek_v4_pro**: $2.400 in / $4.800 out, no free quota
  - **deepseek_v4_pro_0813**: peak $1.32/$3.96, off-peak $0.66/$1.98, 1M free tokens
  - **deepseek_v4_flash_0731**: peak $0.44/$1.32, off-peak $0.22/$0.66, 1M free tokens; moved to peak/off-peak on 2026-08-17
  - **kimi**:
    - **kimi-k3.1-pro**: $2 in ($0.2 cache hit) / $10 out
    - **kimi-k3**: $3 / $15
    - **kimi-k2.7-code**: $0.95 / $4
  - **minimax**:
    - **MiniMax-M2.5**: Beijing only, thinking only, $0.304 / $1.213
- **model_support**:
  - **qwen4-max**: listed, Singapore International, $1.5/$4.5 per Mtok, 1M free tokens
  - **deepseek-v4.1-flash-1017**: listed, Singapore International, peak/off-peak pricing, NO free quota (the undated alias deepseek-v4.1-flash does have 1M)
- **billing**: Per-million-token pricing; snapshot IDs and undated aliases are priced and quota'd as separate models.
- **limits**: No rate limits on this page (see administration/rate-limits).
- **harness_relevance**: The dated snapshot we run as aux (deepseek-v4.1-flash-1017) is priced identically to the alias but carries no free quota; switching the aux model ID to deepseek-v4.1-flash would still have 1M free tokens. Qwen4-max in Singapore is 3.3x DeepSeek peak input and 3.75x output.

### Choose models
**Source:** https://docs.qwencloud.com/developer-guides/getting-started/model-selection
- **purpose**: Scenario-based model picker; emphasizes that model list, prices, versions and rate limits are all region-scoped in the console.
- **facts**:
  - **region_scoping**: Model list, search results, versions, prices and rate limits follow the current region; models can only be compared within one region; a model missing in the new region is flagged with the regions where it is offered.
  - **qwen_text_tiers**:
    - **highest**: qwen4-max
    - **balanced**: qwen3.7-plus
    - **cheapest**: qwen3.8-flash
  - **third_party_text**:
    - deepseek-v4-pro-0813
    - deepseek-v4.1-flash-1017 (text generation + vision understanding)
    - kimi-k3
    - glm-5.3
  - **vision_models**:
    - qwen4-max
    - qwen3.7-plus
    - qwen3.8-omni-flash
  - **other_categories**:
    - decision-model
    - qwen-image-3.0-pro / wan2.7-image-pro
    - wan3.0-video / wan3.0-video-prime / happyhorse-1.1 t2v-i2v-r2v
    - happyoyster world models
    - qwen-audio-3.1 ASR/TTS family
    - qwen3.7-text-embedding / text-embedding-v4 / qwen3-rerank
  - **third_party_note**: Same API format as Qwen models.
- **model_support**:
  - **qwen4-max**: listed as top text + vision model
  - **deepseek-v4.1-flash-1017**: listed as third-party text + vision model
- **billing**: None on page.
- **limits**: None on page.
- **harness_relevance**: Confirms deepseek-v4.1-flash-1017 is a first-class third-party text+vision model on the same API format, i.e. safe as the aux/vision fallback without a protocol switch.

### Pricing
**Source:** https://docs.qwencloud.com/developer-guides/getting-started/pricing
- **purpose**: How billing works per modality, with the built-in tool fee table and cost-saving levers.
- **facts**:
  - **free_quota**: New Singapore users only; other regions have no free quota; failed API calls are not charged and do not consume free quota.
  - **currency**: USD in every region; prices differ by region and by service deployment scope.
  - **qwen4_max_sgd**:
    - **input**: 1.5
    - **output**: 4.5
    - **cache_write_5m**: 1.875
    - **cache_write_1h**: 3
    - **cache_read_explicit_or_implicit**: 0.075
  - **qwen4_max_beijing_global**:
    - **input**: 1.413
    - **output**: 4.24
    - **cache_write_5m**: 1.767
    - **cache_write_1h**: 2.827
    - **cache_read**: 0.071
  - **qwen4_max_batch**: China North 2 only: Batch File $0.707 in / $2.12 out; Batch Chat limited-time 50% off (original $1.413/$4.24)
  - **text_billing_rules**:
    - Per million tokens, input and output priced separately
    - Tiered pricing: all tokens of a request billed at the matched tier
    - Thinking tokens count as output tokens
    - Batch File = 50% of real-time rates
    - Batch and cache discounts cannot be combined
  - **other_modality_billing**:
    - **image**: per input and per successful output image; resolution tiers possible
    - **video**: per second generated; some models also bill input video (wan3.0-video, wan2.7-r2v, wan2.7-videoedit, happyhorse-1.0-video-edit; wan2.1-vace-plus exempt)
    - **tts**: per 10,000 input characters; a Chinese character counts as 2
    - **stt**: per second of audio
    - **s2s**: per million tokens by modality, history re-billed each turn
    - **embedding**: per million input tokens, output free
  - **built_in_tool_fees_per_1000_calls**:
    - **web_search**:
      - **Singapore**: 10
      - **Beijing**: 0.573411
      - **Frankfurt**: 0.573411
      - **Hong Kong**: 0.573411
      - **Tokyo**: 0.573411
      - **US_Virginia**: 0.573411
    - **web_extractor**: Free (limited time) in all regions
    - **code_interpreter**: Free (limited time) in all regions
    - **image_search**:
      - **Singapore**: 8
      - **Beijing**: 6.881
      - **other_regions**: not offered (Singapore and Beijing only)
  - **critical_fee_rule**: Function calling and MCP have NO tool fees — tool descriptions count as input tokens.
- **model_support**:
  - **qwen4-max**: explicit price table (see qwen4_max_* keys)
  - **deepseek-v4.1-flash-1017**: not named here; third-party prices are on model-prices
- **billing**: See facts; built-in tools are the only per-call fees, and two of the three text-relevant ones are currently free.
- **limits**: No rate limits; notes batch availability (Singapore + Beijing).
- **harness_relevance**: Decisive for cost design: function calling costs zero in tool fees (only schema tokens), web_search costs $10/1k in Singapore vs $0.573/1k in every other region (17x), and web extractor + code interpreter are currently free — so routing through a non-Singapore pay-as-you-go region is far cheaper for search-heavy work, but Token Plan is Singapore-only.

### Regions, deployment scopes, and endpoints
**Source:** https://docs.qwencloud.com/developer-guides/getting-started/regions
- **purpose**: Region IDs, workspace/scope model, all Base URLs (pay-as-you-go and Token Plan), feature availability matrix, and a 401 troubleshooting section.
- **facts**:
  - **regions**:
    - **ap-southeast-1**: Singapore
    - **cn-beijing**: China North 2 (Beijing)
    - **eu-central-1**: Germany (Frankfurt)
    - **cn-hongkong**: China (Hong Kong)
    - **ap-northeast-1**: Japan (Tokyo)
    - **us-east-1**: US (Virginia)
  - **concepts**:
    - **region**: where requests are received and data stored; own endpoint, keys, workspaces, model list
    - **workspace**: unit organizing keys, model access, rate limits within a region
    - **service_deployment_scope**: where inference runs; chosen per workspace in Frankfurt/HK/Tokyo/US; immutable after creation; does not change Base URL
    - **base_url**: contains only the region ID, no workspace ID; the API key identifies the workspace
  - **scopes**:
    - **ap-southeast-1**: International (nodes outside Chinese mainland)
    - **cn-beijing**: Chinese mainland
    - **eu-central-1**: Global or EU
    - **cn-hongkong**: Global or China (Hong Kong)
    - **ap-northeast-1**: Global or Japan
    - **us-east-1**: Global or US
  - **payg_domains**: {region}.maas.qwencloudapi.com
  - **paths**:
    - **openai**: /compatible-mode/v1 (Chat Completions and Responses)
    - **anthropic**: /apps/anthropic
    - **dashscope_http**: /api/v1
    - **dashscope_ws**: wss://{region}.maas.qwencloudapi.com/api-ws/v1/inference
    - **realtime_ws**: wss://{region}.maas.qwencloudapi.com/api-ws/v1/realtime
  - **singapore_alias**: maas.qwencloudapi.com (no region ID) is the Singapore endpoint, equivalent to ap-southeast-1.maas.qwencloudapi.com
  - **token_plan**:
    - **availability**: Singapore only
    - **domain**: token-plan.maas.qwencloudapi.com (no region ID)
    - **openai_url**: https://token-plan.maas.qwencloudapi.com/compatible-mode/v1
    - **anthropic_url**: https://token-plan.maas.qwencloudapi.com/apps/anthropic
    - **key_prefix**: sk-sp-
    - **rule**: Token Plan is available only in Singapore and uses its own endpoint and API key. It does not use the region domains above. Keys are separate from pay-as-you-go keys and cannot be used interchangeably.
  - **feature_matrix_notable**:
    - **token_plan**: Singapore only
    - **free_quota**: Singapore only
    - **batch**: Singapore + Beijing only
    - **alerts**: Singapore only
    - **datasets/fine-tuning/evaluation/deployment**: Singapore + Beijing only
  - **troubleshooting_401**: API returns an authentication error (401): the API key and the Base URL are from different regions, or a Token Plan key is used with a pay-as-you-go endpoint (or the reverse). Use an API key created in the same region as the Base URL.
  - **other_troubleshooting**: Model not found = model not offered in that region; missing workspaces/keys = they belong to the region where created; billing pages are not region-filtered (Analytics > Usage is).
- **model_support**:
  - **qwen4-max**: offered in Singapore, Beijing and Global; model availability must be checked per region
  - **deepseek-v4.1-flash-1017**: not named; must be verified in the region's model-prices tab
- **billing**: Billing pages (Billing Overview, Order Details, Pay-as-you-go) are cross-region and not filtered by region/workspace; only Analytics > Usage follows the selected region.
- **limits**: None numeric; feature availability only.
- **harness_relevance**: This is the authoritative explanation for our 401: sk-sp- keys authenticate ONLY against token-plan.maas.qwencloudapi.com (Singapore, no region ID). Our configured base_url is the correct Token Plan host, so an sk-sp 401 means key/plan mismatch — pay-as-you-go key used instead, expired or unsubscribed plan, truncated key, or a key pasted alongside a region endpoint (e.g. ap-southeast-1). A Token Plan key cannot be pointed at cn-beijing/eu-central-1 no matter what.

### Free quota
**Source:** https://docs.qwencloud.com/resources/free-quota
- **why_fetched**: Linked from every assigned page; defines what free quota excludes.
- **facts**:
  - **validity**: 90 days; starts at account activation for new-user quota, or at model release date for models released after signup
  - **per_model**: Each model has its own quota, typically 1,000,000 tokens; dated snapshot and undated alias are separate models with separate quotas
  - **counting**: Remaining quota is one combined input+output total, not tracked separately
  - **excluded_costs**:
    - Batch calls
    - Built-in tool call fees (web search, image search, etc.)
    - Model fine-tuning
    - Model deployment
    - Custom models (fine-tuned, deployed)
  - **region**: Singapore only, with a Singapore-created key against the Singapore endpoint
  - **token_plan_rule**: Model calls made with Token Plan dedicated API keys (sk-sp-) directly consume Token Plan Credits, not free quota. To use free quota, use an API Key from the Pay-As-You-Go section.
  - **free_quota_only**: Toggle per model or all models on the Free Tier page; blocks calls after exhaustion; error code AllocationQuota.FreeTierOnly when unverified account hits the cap
  - **no_new_quota**: Signing up for a new account does not grant an additional free quota
- **harness_relevance**: Confirms we cannot spend free quota through our sk-sp key, and that even on a pay-as-you-go key the free quota would not cover web-search tool fees.

### Token Plan
**Source:** https://docs.qwencloud.com/token-plan/overview
- **why_fetched**: Linked from pricing/latest-model; defines the subscription product behind sk-sp keys.
- **facts**:
  - **what**: AI model subscription billed in Credits, for interactive use in compatible AI tools
  - **editions**: Individual (Lite, Essential, Standard, Pro; monthly/quarterly/yearly; Credit Packs) and Team Edition (Standard/Pro/Max seats; shared Credit Pack; data not used for training)
  - **coverage**: One subscription across Claude Code, Cursor, Qwen Code, Codex, Qoder, OpenClaw etc.; text, image, video, speech and real-time models; plus Harness tools such as web search and code interpreter
  - **protocols**: OpenAI and Anthropic compatible; any tool with custom Base URL + API key
  - **self_built_tool_rule**: A self-developed tool that does not call the standard APIs cannot be configured with a dedicated API key, so it cannot draw down your subscription quota; use a pay-as-you-go key (sk- or sk-ws-) instead
  - **region**: Purchase and use only in Singapore; entry hidden in other regions
  - **keys**: sk-sp- prefix, generated on the Token Plan page, cannot be viewed again
  - **interchangeability**: Token Plan keys are separate from pay-as-you-go keys and cannot be used interchangeably
  - **hermes_listed**: Hermes Agent is an officially listed supported client
- **harness_relevance**: Token Plan is a first-class path for us (Hermes Agent is a listed client, and built-in tools/Harness tools are explicitly in scope), but it is an interactive-development subscription, Singapore-only, with its own endpoint — not a drop-in replacement for a regional pay-as-you-go key.

### Usage and quota (Token Plan)
**Source:** https://docs.qwencloud.com/token-plan/token-plan-usage-quota
- **why_fetched**: Answers whether built-in tool fees land on Credits.
- **facts**:
  - **billing_boundary**: sk-sp- keys deduct only from Token Plan quotas and Credit Packs; sk- keys use pay-as-you-go; free quota, resource plans, savings plans and balance are independent of Token Plan quota
  - **deduction_order**:
    - Current subscription month's plan quota
    - Individual auto-deducts Credit Packs; Team deducts shared pack, soonest-expiring first
    - Then calls that consume Credits are blocked — NOT auto-converted to pay-as-you-go
  - **reset**: Restores to full monthly quota each subscription month, on the subscription anniversary date; unused quota does not carry over
  - **credits**: Credits are a unified unit, not equal to tokens; consumed by input, cached and output tokens at per-model rates
  - **tool_rule**: Tool calls: built-in tools, MCP tools and subtasks invoked through the model API increase the number of model calls and consume Credits.
  - **night_discount**: Credits discount 22:00-08:00 UTC+8 on some models (per-edition model lists)
  - **misconfig_risk**: Using the general endpoint ap-southeast-1.maas.qwencloudapi.com or a Coding Plan key instead of the sk-sp key + Token Plan Base URL produces pay-as-you-go charges that cannot be offset or refunded
  - **usage_zero**: A non-Token Plan key used in the tool
  - **upgrade_formula**: Prorated: (new tier price - old tier price) x remaining days / 30; quota addition = remaining days/30 x quota difference, rounded up
- **harness_relevance**: Built-in tool usage on Token Plan is NOT a separate USD per-call fee — it is absorbed as extra Credits-consuming model calls. That is a materially different cost model from pay-as-you-go ($10/1k searches), and it also means every built-in tool round-trip inflates Credits via context growth.

### Token Plan FAQ
**Source:** https://docs.qwencloud.com/token-plan/token-plan-faq
- **why_fetched**: Linked from Token Plan overview; holds the error-code table and usage-policy limits.
- **facts**:
  - **built_in_tools_definition**: Capabilities provided by the model — web search, text-to-image search, reverse image search, web scraping, code interpreter — automatically triggered when you call a model through the Responses API and deducted from Credits; both editions support them
  - **trial**: Token Plan itself provides no trial quota or free tokens
  - **thinking_controls**: Hybrid thinking: enable_thinking, reasoning_effort, thinking_budget (1..262144). On qwen4-max you cannot set both reasoning_effort and thinking_budget. auto model does not support thinking_budget
  - **errors**:
    - **401 InvalidApiKey**: no key in header; or pay-as-you-go key used by mistake; subscription expired; key copied incompletely
    - **401 Incorrect API key provided**: used the general QwenCloud Base URL ap-southeast-1.maas.qwencloudapi.com by mistake — use the Token Plan Base URL
    - **403 AccessDenied.Unpurchased**: model supported only by Team Edition
    - **404 model_not_found**: misspelled or not in the plan's supported model list
    - **429 Requests rate limit exceeded**: rate limit, not quota; wait ~1 minute, reduce concurrency
    - **429 insufficient_quota**: plan or Credit Pack quota exhausted
    - **502 Bad Gateway**: retry later
  - **auth_pairing**: Token Plan = sk-sp- + token-plan.maas.qwencloudapi.com; Pay-as-you-go = sk- + https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1
  - **concurrency_recommendation**:
    - **Lite**: 1-2 agents
    - **Essential**: 2-3 agents
    - **Standard**: 3-4 agents
    - **Pro**: 6-8 agents
  - **rate_limits**: Adjusted dynamically with load; plan rate limits cannot be increased; Individual may queue during peak hours, Team Edition does not
  - **policy**: production_api_automation_prohibited: Token Plan Individual is for individual interactive development through officially designated tools; using the API key for production automated services, batch scripts, or scheduled background tasks is not allowed
  - **sharing**: Individual is single-user; one key may be used on multiple devices you own; resetting the key invalidates the old one immediately
- **harness_relevance**: Two hard constraints for our design: (1) built-in tools trigger only via the Responses API, which is exactly the surface where code interpreter conflicts with function calling; (2) running this harness as a production/scheduled service on a Token Plan Individual key is explicitly out of policy — Team Edition or pay-as-you-go is the compliant path.

### Use built-in model tools (Token Plan)
**Source:** https://docs.qwencloud.com/token-plan/best-practices/built-in-tools
- **why_fetched**: Linked from the Token Plan FAQ definition; the concrete enablement path for built-in tools.
- **facts**:
  - **tools**:
    - Web search
    - Code interpreter (Python sandbox for math/data analysis)
    - Web scraping (fetch a URL and extract content)
    - Reverse image search
    - Text-to-image search
  - **supported_models**: Any model that supports the Responses API can use built-in model tools; supported tools may vary by model; actual invocation results prevail
  - **pricing**: Built-in model tools are billed per successful invocation, and fees are deducted from your plan Credits
  - **usage**: Switch the model in your AI coding tool to one that supports built-in model tools and ask questions directly; the model automatically invokes the tool based on the question, without any additional configuration
- **harness_relevance**: On the CHAT surface there is no working request-level tool declaration for these on Token Plan (no enable_* boolean fires, no tool schema to send — probe A6). On the RESPONSES surface a `tools` array IS required and works (probes A1/A2/A4/A5: `tools=[{"type":"web_search"}]` etc.). The "no collision with function calling" claim applies to the chat surface only; Responses built-ins + CLIENT function tools in one request remain UNTESTED (see Part E). The trade-off is zero control: no way to force or suppress a search per turn, and every invocation costs Credits.

### Hermes Agent (client guide)
**Source:** https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/hermes-agent
- **why_fetched**: Linked from Token Plan overview; directly documents our harness.
- **facts**:
  - **provider_rule**: When using qwen4-max, keep provider set to custom. Do not set it to anthropic; otherwise the model name is rewritten and the request returns 400.
  - **context_output**: 1M-token context; max output 131,072 non-thinking; 262,144 thinking + final answer; defaults reasoning_effort=high, thinking_budget=131072
  - **install**: curl -fsSL https://raw.githubusercontent.com/NousResearch/hermes-agent/main/scripts/install.sh | bash; Windows requires WSL2
  - **cli_flow**: hermes model -> Qwen -> Alibaba Cloud (Token Plan) -> paste Token Plan key -> keep default Base URL -> select model
  - **config_yaml_token_plan**:
    - **model**:
      - **default**: auto
      - **provider**: custom
      - **base_url**: https://token-plan.maas.qwencloudapi.com/compatible-mode/v1
      - **api_key**: ***
  - **config_yaml_anthropic_alt**:
    - **base_url**: https://token-plan.maas.qwencloudapi.com/apps/anthropic
    - **api_mode**: anthropic_messages
  - **caveat**: The provider list may include models your plan does not support; the plan's supported model list is authoritative.
- **harness_relevance**: Our exact configuration is the documented default (provider: custom, default: auto, Token Plan base URL). The provider=anthropic trap is a real 400 source, and the 'provider list may include unsupported models' note explains 404/403 surprises when switching to a model the plan does not carry.

### Rate limits
**Source:** https://docs.qwencloud.com/developer-guides/administration/rate-limits
- **why_fetched**: Linked from latest-model; the only numeric throughput data for qwen4-max.
- **facts**:
  - **model**: RPM (requests/min) and TPM (tokens/min) per model, applied at account level within each region and shared across all workspaces and keys in that region; per-second equivalents RPS=RPM/60, TPS=TPM/60, so bursts can throttle below the minute limit
  - **qwen4_max**:
    - **Beijing**: dynamic autoTPM
    - **Singapore**: dynamic autoTPM, tiers 5,000,000 / 10,000,000 / 20,000,000 TPM
    - **Frankfurt/HongKong/Tokyo/US**: fixed 30,000 RPM and 5,000,000 TPM
  - **scoping**: Default workspace uses account-level limits; sub-workspaces can set lower per-model RPM/TPM; temporary increases requestable per model (qwen3.6-plus, qwen3.6-flash, qwen3.5-flash, qwen3.5-plus, qwen-plus, qwen-plus-latest, qwen3.7-max, text-embedding-v4, qwen3-vl-plus, qwen-flash) — qwen4-max is not on that list
  - **errors**:
    - **Requests rate limit exceeded**: RPM
    - **Allocated quota exceeded**: TPM
    - **Request rate increased too quickly**: surge protection even below RPM/TPM
  - **reset**: Limits reset within one minute
  - **batch**: Batch jobs are not subject to real-time rate limits but may queue
- **harness_relevance**: qwen4-max gets 5M+ TPM in Singapore/Beijing but only 30k RPM / 5M TPM elsewhere; a 1M-context agent loop with parallel tool calls can hit TPM before RPM. Backoff on 429 with a fallback model (e.g. deepseek-v4.1-flash-1017) is the documented mitigation.

### C2. Administration + security/compliance (6 pages)


### API keys
**Source:** https://docs.qwencloud.com/developer-guides/administration/api-keys
- **path**: administration/api-keys
- **purpose**: Central place to create/manage all credentials: pay-as-you-go keys and Token Plan keys, and to state which key pairs with which endpoint/billing mode.
- **key_facts**:
  - Two key families. Pay-as-you-go keys start with `sk-ws-` (older keys `sk-`). Token Plan keys start with `sk-sp-`.
  - A pay-as-you-go key belongs to exactly one region AND one workspace in that region, and inherits that workspace's model access and rate limits.
  - Token Plan is available only in Singapore; its keys are separate from pay-as-you-go keys. Seat assignment / member management lives at https://tokenplan-enterprise.qwencloud.com.
  - Pairing table: pay-as-you-go key -> the model's pay-as-you-go endpoint in the key's region (`{region}.maas.qwencloudapi.com`); Token Plan `sk-sp-` key -> the dedicated Token Plan endpoint for the capability (`token-plan.maas.qwencloudapi.com`). 'Keys and endpoints are not interchangeable.'
  - Token Plan covers only models listed for the Individual or Team edition; check the exact model ID before subscribing or calling.
  - Images, video and audio have their own endpoints (multimodal integration guides); they are not callable through the text chat base URL with plan credits.
  - Console flow: pick region (upper right) -> API Keys page -> workspace switcher at bottom of sidebar -> Create API key -> description -> Generate Key. The full key is shown only once; afterwards only a masked version.
  - Each workspace supports up to 20 API keys.
  - Pay-as-you-go key management: search by description, edit description, delete (permanent, requests fail immediately), enable/disable toggle (disabled keys reject all requests), view per-key cost. Table columns: ID, API Key (masked), Description, Created, Cost, Status, Actions.
  - Token Plan key management: Individual and Team tabs; table shows API Key (masked), API Key Status, Plan, Days Remaining, Actions (Reset, Manage plan). Reset regenerates the key and invalidates the old one immediately.
  - Token Plan section also displays Base URLs for both OpenAI-compatible and Anthropic-compatible protocols.
  - Workspace scoping: default-workspace keys can call all available models with account-level rate limits; sub-workspace keys can only call models granted to that workspace, under that workspace's configured limits.
  - Region scoping: a pay-as-you-go key works ONLY with the endpoint of the region where it was created. 'Calling another region's endpoint with it returns an authentication error.' The API Keys page lists only the current region+workspace; switching regions neither copies nor deletes keys.
  - Token Plan keys work only with the Token Plan endpoint (`token-plan.maas.qwencloudapi.com`).
  - Billing isolation: 'API calls via DashScope endpoints use pay-as-you-go billing and will not consume your Token Plan subscription quota.' A Token Plan subscription does not cover calls made with pay-as-you-go keys/endpoints.
  - Security guidance: env vars or secrets manager, server-side only, rotate regularly, separate keys/workspaces per environment.
- **constraints**:
  - Max 20 API keys per workspace.
  - Key value displayed once only; loss requires creating a new key.
  - Deleting a key cannot be undone; in-flight async tasks created with it continue running and may still bill.
  - Do not mix key types and endpoints; a mismatch is an authentication error, not a permission downgrade.
- **harness_relevance**:
  - Confirms our base_url https://token-plan.maas.qwencloudapi.com/compatible-mode/v1 is the only correct endpoint for the sk-sp- key in use. Any aux/model call routed to a regional `{region}.maas.qwencloudapi.com` URL with that same key will fail auth.
  - Because the key alone determines workspace/region context, no workspace header is needed or documented for chat calls.
  - If aux calls are configured with a different provider base_url (e.g. ap-southeast-1) while reusing the sk-sp key, expect 401 on exactly those calls while the main model keeps working - a signature consistent with 'some endpoints 401'.

### Dynamic rate limiting
**Source:** https://docs.qwencloud.com/developer-guides/administration/dynamic-rate-limits
- **path**: administration/dynamic-rate-limits
- **purpose**: Explains the autoTPM tier system applied to selected models: TPM floor per tier, monthly re-tiering, and soft-limit semantics.
- **key_facts**:
  - Applies to some models only. The TPM limit value is adjusted monthly based on historical consumption, and 'the actual available TPM is no lower than the rate limit value'.
  - Soft rate limiting: when volume reaches the limit value, throttling is NOT applied if the platform still has spare capacity, so observed throughput can exceed the nominal TPM. This is expected behavior.
  - Granularity is account + model: call volume from ALL workspaces and API keys under one account aggregates into that account's TPM quota for that model, sharing one limit.
  - A workspace may set a separate per-model limit; workspaces without one share the account-level quota.
  - Under dynamic limiting, RPM is deliberately large and is not normally triggered, so no separate RPM setting is needed.
  - qwen4-max uses dynamic autoTPM tiers only in Beijing and Singapore: Tier1 5,000,000 / Tier2 10,000,000 / Tier3 20,000,000 TPM. Other regions are fixed RPM 30,000 and TPM 5,000,000.
  - Tier table (T1/T2/T3 TPM): qwen4-max 5M/10M/20M; qwen3.8-max 2M/5M/10M; qwen3.8-max-0902 1.5M flat; qwen3.8-flash 2.5M/5M/10M; qwen3.8-omni-flash 2M/5M/10M; qwen3.8-2.4t-a95b 5M flat; qwen3.8-27b 5M flat; deepseek-v4.1-flash-1017 1.2M flat; deepseek-v4.1-flash 1.2M flat; deepseek-v4-pro-0813 1.2M/5M/10M; kimi-k3 1.2M/5M/10M; glm-5.3 5M flat; glm-5.3-prime 2M flat.
  - Tier basis = QwenCloud platform consumption amount, computed per calendar-month billing cycle.
  - Notification on the 10th of each month; new tier effective on the 15th.
  - Adjustment direction is upgrade or unchanged only - tiers never downgrade.
- **constraints**:
  - Plan/account TPM cannot be raised beyond the assigned tier through the console; the doc directs quota-increase requests to an account manager.
  - Tier assignment is consumption-based, not requestable in advance.
  - No downgrade path, so a high tier persists.
- **harness_relevance**:
  - Our auxiliary model deepseek-v4.1-flash-1017 sits at a flat 1,200,000 TPM in every tier - it gains nothing from tier upgrades and is the tightest ceiling for a chatty harness that fires many aux calls per turn.
  - The limit is per account+model, so concurrent sessions/subagents share the same 1.2M TPM aux pool; parallelism does not buy extra aux throughput.
  - qwen4-max gets 5M-20M TPM in Singapore, so main-loop turns are far less likely to be the bottleneck than aux fan-out.
  - Soft limiting means short bursts above the nominal value may still succeed, but relying on that is undocumented headroom, not a guarantee.

### Rate limits
**Source:** https://docs.qwencloud.com/developer-guides/administration/rate-limits
- **path**: administration/rate-limits
- **purpose**: Defines RPM/TPM, per-region account-level enforcement, how to inspect and override limits per workspace, temporary increases, and 429 error semantics.
- **key_facts**:
  - RPM = requests per minute; TPM = tokens per minute, per model.
  - Limits apply at account level within each region and are shared across all workspaces and API keys of that account in that region. Each region has its own limits and its own model availability.
  - Per-second enforcement: RPS = RPM/60, TPS = TPM/60. Bursts inside a single second can throttle even when the per-minute total is under the limit.
  - qwen4-max: Beijing/China and Singapore/International are Dynamic (see dynamic-rate-limits); Frankfurt, Hong Kong, Tokyo, US (Virginia) are fixed RPM 30,000 / TPM 5,000,000.
  - Where to read limits: default workspace -> Model Marketplace (https://www.qwencloud.com/models) model detail page, 'Rate Limits and Context' section, reflecting the region selected in the console. Sub-workspaces -> Settings > Workspaces > Edit > Edit Models, each model shows Calls / min (RPM) and Tokens / min (TPM).
  - Per-workspace limit setting: Edit Models -> add models -> set Calls / min and Tokens / min -> Apply -> Submit. Values cannot exceed the account-level limits. The default workspace uses account-level limits and cannot be modified.
  - Temporary increase: Settings > Rate Limits > 'Increase rate limit temporarily' -> select model -> enter Token Rate Limit (Tokens / 60 s); dialog shows Current Quota and Upper Limit -> Submit. History is kept under 'Rate Limit Increase Records' (Submitted At, Model Code, Account TPM Limit).
  - Models documented as supporting temporary increases: qwen3.6-plus, qwen3.6-flash, qwen3.5-flash, qwen3.5-plus, qwen-plus, qwen-plus-latest, qwen3.7-max, text-embedding-v4, qwen3-vl-plus, qwen-flash. The list may change; console is authoritative.
  - Unused temporary capacity may be downsized back to defaults after a period of inactivity.
  - 429 error semantics: 'Requests rate limit exceeded' / 'You exceeded your current requests list' = RPM; 'Allocated quota exceeded' / 'You exceeded your current quota' = TPM; 'Request rate increased too quickly' = surge protection triggered even below RPM/TPM.
  - Limits reset within one minute.
  - Best practices: smooth request rate (constant-rate scheduling, exponential backoff, request queue), fall back to a backup model on 429, split large tasks/batches, prefer latest model versions (typically higher limits), use the Batch API in Singapore and Beijing (not subject to real-time limits, but queuing/processing delays).
- **constraints**:
  - Workspace limits are ceilings below the account limit, never above.
  - qwen4-max is not in the documented temporary-increase model list (only qwen3.7-max and lower tiers are), so qwen4-max headroom comes from tiers/account manager, not the console request form.
  - Per-second burst throttling can fire while minute-level usage looks compliant - the practical constraint for an agent loop that batches tool results and then fires many calls.
- **harness_relevance**:
  - A turn that issues one main call plus N parallel aux calls creates a sub-second burst; TPS-style enforcement means pacing/backoff is required, not just staying under TPM.
  - 429 text must be distinguished: 'insufficient_quota' style exhaustion (Token Plan) is not the same as 'Requests rate limit exceeded' (pacing) - retry policy should differ.
  - Recommended pattern from the doc (AsyncOpenAI + APIStatusError status_code 429 -> fallback model) maps directly onto our main/aux fallback design.

### Workspaces
**Source:** https://docs.qwencloud.com/developer-guides/administration/workspace
- **path**: administration/workspace
- **purpose**: Workspaces are the unit of resource isolation, model permission, per-model rate limit, API key ownership and billing separation.
- **key_facts**:
  - Each workspace has its own API keys, model access and usage quotas; supports isolation per team/project, per-model limits, independent key management, separate usage/billing tracking.
  - Workspaces are per-region: a workspace, its keys and its model permissions exist only in the region where created. Each region auto-creates its own default workspace on first open.
  - Create: Settings > Workspaces > Create workspace; name up to 30 characters.
  - Service deployment scope must be chosen in Germany (Frankfurt), China (Hong Kong), Japan (Tokyo) and US (Virginia): a specific geographic boundary for compliance, or 'Global' for a larger inference pool. Singapore and China North 2 (Beijing) need no selection. The scope does not change the Base URL (which contains only the region) and cannot be changed after creation. Default workspace uses Global in scope-bearing regions.
  - Optional model grant: 'Authorize all existing and future models (model calling only)' grants every model including future launches.
  - Workspace list shows name, workspace ID, service deployment scope, created time; labels Current (active, drives API Keys + Analytics views) and Default (created at sign-up, undeletable, renameable).
  - Edit panel: rename (<=30 chars); Total API Keys counter (e.g. 0/20); model permissions via Edit Models - search by name, filter by Model Author or type, select models, optionally Select All Models on This Page, set Calls / min (RPM) and Tokens / min (TPM, when the model supports token metering), Select (N), then Submit.
  - Workspace RPM/TPM cannot exceed account-level limits for that model; current limits are visible on the Analytics usage page.
  - Model selection dialog is paginated and selections on one page may not carry over - save per page.
  - Default workspace shows 'All models authorized' with account-level limits and its model permissions cannot be changed; customization requires a sub-workspace.
  - Hard limits: 10 workspaces per account including default; 20 API keys per workspace; 30-character workspace name.
  - Workspace ID lookup: Workspaces page 'Workspace ID' column; request log Details > JSON `workspace_id` field; Try AI page `workspaceId` URL parameter. The workspace switcher shows names only.
  - How to call models from a specific workspace: use an API key that belongs to it - 'The key determines the workspace context for the API call.' No header, query parameter, or body field for workspace is documented.
- **constraints**:
  - Workspace count ceiling 10 (incl. default); 20 keys per workspace; name <= 30 chars.
  - Service deployment scope is immutable after creation and does not alter base_url - two workspaces in the same region share a URL but can differ in where inference runs.
  - Default workspace cannot be deleted and its model permissions/limits cannot be edited.
- **harness_relevance**:
  - There is no workspace header to set for API calls; workspace selection is entirely via which key is presented. Any harness config field for a 'workspace id' header would be meaningless on this API.
  - Splitting dev/prod into sub-workspaces changes model availability and can impose lower per-model RPM/TPM than account limits - a plausible cause of 429s that look like account throttling but are workspace caps.
  - For Token Plan (sk-sp) this model does not apply: seat/member management is in the Token Plan portal, not the workspace/API-key workspace switcher.

### Audit & access logs
**Source:** https://docs.qwencloud.com/developer-guides/security-compliance/audit-logs
- **path**: security-compliance/audit-logs
- **purpose**: Describes the only usage-audit surface: the Analytics dashboard plus request-level logs. There is no separate audit-log API documented on this page.
- **key_facts**:
  - Analytics page (home.qwencloud.com/analytics/pay-as-you-go/usage) shows aggregated per-workspace metrics: Tokens (switchable to Count, Seconds, Characters, API Calls), Total Requests by model and period, Avg Time to First Token, Avg Latency, Avg Success Rate.
  - Filters: time range, model, API key; granularity By Day or By Hour.
  - Per-model operational metrics include average TPM and RPM, total and successful requests, average success rate, average TTFT, average latency.
  - Logs page (home.qwencloud.com/analytics/pay-as-you-go/request-logs) gives request-level trails: per-request token usage, latency, status codes.
  - Only pay-as-you-go call logs are shown. Retention is 14 days.
  - Request logs record metadata only - no prompts, responses, HTTP headers, or request bodies.
- **constraints**:
  - Token Plan (sk-sp) traffic is not represented in these logs.
  - 14-day retention; no long-term export described.
  - No payload capture, so prompt/completion debugging must come from the client side.
- **harness_relevance**:
  - Per-request token usage and status codes are the practical way to attribute aux-call spend and to confirm 401/429 patterns per key - but only for pay-as-you-go keys, and only for 14 days.
  - Because headers/bodies are absent, a 401 cannot be diagnosed from logs beyond status code + workspace_id; the key/endpoint pairing must be checked in config.

### Data security & privacy
**Source:** https://docs.qwencloud.com/developer-guides/security-compliance/data-security
- **path**: security-compliance/data-security
- **purpose**: Encryption, data location/residency, key hygiene, and mandatory content moderation behavior.
- **key_facts**:
  - Encryption in transit: TLS 1.2 or later for all API connections. At rest: AES-256 for stored data including API keys and account information.
  - Three location determinants: (1) a resource belongs to the region where created - workspaces and API keys are not copied across regions; (2) inference runs in the workspace's service deployment scope, which may be bounded geographically (e.g. EU, Japan); (3) request data is stored in the region whose endpoint you call.
  - Residency guidance: choose the region where data must be stored plus a matching service deployment scope.
  - API key security: never hardcode or commit keys; separate dev/prod keys; rotate; restrict via workspace-scoped keys.
  - Content moderation: 'All API requests pass through automatic content moderation that screens both inputs and outputs' for harmful, illegal or inappropriate content.
  - Developer responsibilities: input validation, appropriate max_tokens, application-layer rate limiting, monitoring inputs and outputs.
- **constraints**:
  - Content moderation is not opt-out on this page - agent traffic (including fetched web text passed into prompts) is screened in both directions.
  - Service deployment scope is fixed at workspace creation (cross-reference: administration/workspace), so residency cannot be changed later without a new workspace.
  - Data is stored in the region of the endpoint called, not the region of the key - relevant if a harness mixes endpoints.
- **harness_relevance**:
  - Two-way moderation can truncate or reject tool results and model output mid-loop; the harness needs a retry/repair path for content-filter rejections rather than treating them as transport errors.
  - Token Plan inference is Singapore-only, so all harness traffic is Singapore-resident by construction.

### C3. Run and scale (7 pages + batch child)


### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/async-task-management
- **id**: async-task-management
- **purpose**: Two async systems: Task API (media gen / ASR, submit+poll) and Batch API (bulk text/embeddings JSONL, 50% off).
- **params**:
  - **name**: X-DashScope-Async
  - **shape**: header, value "enable"
  - **note**: forces async on dual-mode APIs (image gen); video is always async
  - **name**: task_id
  - **shape**: string at output.task_id
  - **note**: used for poll/cancel
  - **name**: GET /api/v1/tasks/{task_id}
  - **shape**: poll endpoint
  - **note**: states PENDING|RUNNING|SUCCEEDED|FAILED|CANCELED|UNKNOWN
  - **name**: POST /api/v1/tasks/{id}/cancel
  - **shape**: no body
  - **note**: PENDING only; RUNNING cannot be canceled
  - **name**: GET /api/v1/tasks/
  - **shape**: ?start_time=YYYYMMDDhhmmss&end_time=&status=&model_name=&api_key_id=&page_no=&page_size=
  - **note**: 24h max range; default last 24h
- **constraints**:
  - Task endpoints are native /api/v1 (DashScope style), not /compatible-mode/v1; no async chat-completion-with-tools path exists.
  - Task data and result URLs retained 24h only; download immediately.
  - Each POST creates a new task even with identical params; retries duplicate cost.
  - Task query/list/cancel share 20 QPS per account.
  - Poll backoff: image 3s start/1.5x/2min timeout; video 15s/1.5x/5min; ASR 5s/1.5x.
  - Batch: 50k requests, 500MB, 1MB/line, one model per file, unique custom_id, 24h default window (max 336h), results 30d, cancel anytime (in-flight finish).
- **billing**: Task API standard pricing; Batch API 50% of standard (input+output), only successful requests billed.
- **relevance**: No async submit/poll for a chat turn returning tool_calls. Loop stays synchronous with its own per-tool timeout/backoff. Batch only for offline eval, never a live turn. 20 QPS matters only for a media sidecar.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/cost-optimization
- **id**: cost-optimization
- **purpose**: Cross-modality cost playbook: fewer/leaner calls, model tiering, batch 50%, context cache, worked example.
- **params**:
  - **name**: max_tokens
  - **shape**: int
  - **note**: hard output cap; primary cost lever
  - **name**: cache_control
  - **shape**: {"type":"ephemeral"} on a content block
  - **note**: explicit cache, min 1024 tokens
  - **name**: prompt_extend
  - **shape**: boolean (image parameters)
  - **note**: disable in production; avoids cost and 3-5s
  - **name**: n
  - **shape**: int
  - **note**: each image billed separately
- **constraints**:
  - Batch and context cache cannot be combined on one request.
  - Cache applies to text and vision only, not image/video/speech.
  - qwen4-max does not follow legacy 10%/20% cache ratios; separate write/read unit prices.
  - qwen-image-3.0 is resolution-tiered: keep output pixel area <= 2,250,000 for the 1k tier; input images billed separately.
  - Batch models named: qwen-max, qwen-plus, qwen-flash (text only).
- **billing**: Text per token, image per image, video per output second, TTS per char, ASR per audio duration. Legacy cache: write 125%, explicit/session hit 10%, implicit hit 20%. Example qwen-plus $0.4/M in, $1.2/M out: 10M+5M workload = $10 standard, $5 batch, $7.44 at 80% implicit cache hit.
- **relevance**: Implicit cache is free and already on but prefix-dependent; explicit breakpoints turn the repeated system+tool block into a 10%-price read; output caps matter because thinking tokens bill as output; batch useful only for nightly eval/embedding.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/latency-optimization
- **id**: latency-optimization
- **purpose**: Seven text latency levers plus modality advice; context cache and streaming are the highest-leverage features.
- **params**:
  - **name**: max_tokens
  - **shape**: int
  - **note**: caps generation phase (slowest)
  - **name**: stop
  - **shape**: string|string[]
  - **note**: terminate at delimiter
  - **name**: stream
  - **shape**: boolean
  - **note**: lowers time-to-first-visible-token; measure TTFT
  - **name**: cache_control
  - **shape**: {"type":"ephemeral"} inside content array
  - **note**: explicit cache; min 1024 tokens
- **constraints**:
  - Output reduction roughly halves latency; input reduction only 1-5% per 50% cut.
  - Any character change in the cached prefix invalidates it.
  - Explicit/session caches expire after 5 min idle; low-traffic agents need keep-alives.
  - Cache is text/vision only.
- **billing**: No direct billing rules; references cache write overhead and 10%/20% hit pricing.
- **relevance**: Agent loop is worst case: stable prompt + tool schemas re-sent every turn with growing history. Priorities: stable prefix with breakpoint after tool defs, cap output/reasoning tokens, stream for early first token, append-only history.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/prime-mode
- **id**: prime-mode
- **purpose**: Higher-TPS tier for latency-sensitive work, activated only by model ID.
- **params**:
  - **name**: model
  - **shape**: "glm-5.2-fast-preview" (text) / "wan3.0-video-prime" (video)
  - **note**: sole activation mechanism; no extra flags or headers
  - **name**: stream
  - **shape**: boolean
  - **note**: reasoning arrives in delta.reasoning_content, answer in delta.content
- **constraints**:
  - Only listed IDs are prime; no Qwen model including qwen4-max.
  - 1.5-2x TPS; flexible throttling — requests still run if capacity exists, so usable TPS >= stated limit.
  - Page never states whether glm-5.2-fast-preview supports function calling.
  - GLM-5.2 returns reasoning_content by default; usage.completion_tokens_details.reasoning_tokens is billed output.
  - Video bills input duration + output duration by output resolution.
- **billing**: Per-token as standard. Singapore glm-5.2-fast-preview: $2.80/M in, $8.80/M out, $0.56/M cache hit. wan3.0-video-prime per second: 480P $0.068, 720P $0.14, 1080P $0.28.
- **relevance**: Does not accelerate the main model, costs ~1.9x qwen4-max on both directions, and its cache read is 7.5x more expensive. At most an aux/fallback after empirically verifying tool_calls.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/safety
- **id**: safety
- **purpose**: Mandatory platform moderation, error codes, ASR word filtering, watermarking, guardrails, data retention.
- **params**:
  - **name**: HTTP 400 error codes
  - **shape**: data_inspection_failed | ip_infringement_suspect | custom_role_blocked | faq_rule_blocked
  - **note**: three data_inspection_failed message variants: input+output, input only, output only
  - **name**: special_word_filter
  - **shape**: {"filter_with_signed":{"word_list":[]},"filter_with_removal":{"word_list":[]},"system_reserved_filter":true}
  - **note**: Fun-ASR only; signed=asterisks, removal=delete; system_reserved_filter default true
  - **name**: watermark
  - **shape**: boolean inside parameters
  - **note**: image/video only, default false
  - **name**: store
  - **shape**: boolean, Responses API
  - **note**: default true retains conversation 30 days; set false
- **constraints**:
  - Moderation cannot be enabled, configured, or disabled; screens inputs and outputs across all modalities, including system messages and full history.
  - Async media blocks surface as task FAILED with output.code=DataInspectionFailed, not HTTP 400.
  - No threshold, category, or bypass parameter exists.
  - ASR filtering: Fun-ASR supported (default filters vendor list), Qwen3-ASR-Flash-FileTranscription always on, Qwen3-ASR-Flash and Qwen-ASR unsupported.
  - Inputs/outputs not retained for training; metadata logged; Responses store=true keeps 30 days.
- **billing**: No separate moderation charge documented; blocked requests have no stated billing, but unchanged retries burn latency and successful-loop tokens.
- **relevance**: An agent ingesting arbitrary web/tool output can trip output moderation mid-loop and get a 400 that looks generic. Needs a non-retryable branch matching data_inspection_failed / ip_infringement_suspect that degrades gracefully (optionally one retry with redacted context). Set store=false to avoid 30-day transcript retention.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/context-cache
- **id**: context-cache
- **purpose**: Core prefix-cache reference: three modes, marker syntax, lookback, cacheable roles, billing exceptions.
- **params**:
  - **name**: cache_control
  - **shape**: {"type":"ephemeral"} on a content block; content must be array
  - **note**: only ephemeral; max 4 markers/request (last four win)
  - **name**: x-dashscope-session-cache
  - **shape**: header value enable
  - **note**: session cache; Responses API + previous_response_id only
  - **name**: tools
  - **shape**: array
  - **note**: tool definitions are cached when a marker exists in messages
- **constraints**:
  - Min 1024 cacheable tokens.
  - Backward prefix match limited to 20 preceding content blocks; beyond that = miss.
  - Explicit and implicit cache mutually exclusive on Chat Completions / DashScope / Anthropic APIs.
  - Cacheable roles: system, user, assistant, tool.
  - Cache isolated per account and per model; never shared.
  - Parallel tool calls: merge consecutive same-role tool results into one tool message or the 20-block window breaks hits.
  - Implicit cache cannot be disabled.
- **billing**: Legacy: write 125%, explicit/session hit 10%, implicit hit 20%. qwen4-max Singapore per M: input $1.5, write 5m $1.875, write 1h $3, read $0.075, output $4.5. Exceptions: qwen3.8-max/0902/2.4t-a95b, qwen3.8-flash, Macaron deviate from general ratios.
- **relevance**: Mechanism that makes a tool loop affordable. Put a marker after system+tool schema (re-read at 5% of input price) and merge parallel tool results so markers stay inside the lookback window. Without merging, N tool messages per turn collapse the hit rate within a few turns.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/explicit-cache-qwen4
- **id**: explicit-cache-qwen4
- **purpose**: Qwen4-specific cache: prompt_cache_breakpoint, automatic caching, 5m/1h TTL, exact qwen4-max pricing.
- **params**:
  - **name**: prompt_cache_breakpoint
  - **shape**: {"mode":"explicit"} on a content block
  - **note**: recommended for new integrations; content must be array
  - **name**: cache_control
  - **shape**: {"type":"ephemeral"}
  - **note**: still compatible and equivalent; use only one of the two per request
  - **name**: prompt_cache_options
  - **shape**: {"mode":"implicit"|"explicit","ttl":"5m"|"1h"} top level (extra_body)
  - **note**: implicit = auto breakpoint at end of input (consumes 1 of 4 slots); explicit without manual breakpoints = no auto breakpoint (implicit cache still applies); ttl alone does nothing
  - **name**: stream_options
  - **shape**: {"include_usage":true}
  - **note**: required to read cache usage when streaming
- **constraints**:
  - Qwen4 series only; Chat Completions / Responses / Anthropic Messages supported, DashScope API not.
  - Prefix >= 1024 tokens or no cache is created (request still succeeds).
  - Max last 4 valid breakpoints; 20 content-block lookback.
  - TTL only 5m or 1h; default 5m.
  - Prefix must be byte-identical; append only — rewriting, removing, or reordering messages or tool definitions kills hits.
  - Concurrent writes to one cache may overwrite; latest expiry not guaranteed.
  - Upgrading 5m->1h rebills the hit portion as 1h creation.
  - Usage fields: cached_tokens, cache_write_tokens, cache_creation_input_tokens (same value, do not sum), cache_type, cache_creation.ephemeral_5m/1h_input_tokens.
- **billing**: qwen4-max USD/M — Singapore: input $1.5, write 5m $1.875, write 1h $3, read $0.075, output $4.5. Beijing/Global: $1.413 / $1.767 / $2.827 / $0.071 / $4.24. Write ~125% (5m) or ~200% (1h) of input; read ~5%.
- **relevance**: Highest-impact config: system+tool block first with breakpoint after it, plus prompt_cache_options {"mode":"implicit","ttl":"1h"} so the moving end-of-input breakpoint covers the transcript and survives >5min tool gaps. At $0.075 vs $1.5, cached input is 20x cheaper: 60k tokens = $0.0045 vs $0.09 per turn. 1h writes at $3/M need ~2 reuses to pay off.

### (untitled)
**Source:** https://docs.qwencloud.com/developer-guides/text-generation/batch
- **id**: batch
- **purpose**: Full Batch API guide: availability, JSONL format, SDK flow, limits, billing.
- **params**:
  - **name**: input_file_id
  - **shape**: string (file-batch-xxx)
  - **note**: reusable when content unchanged
  - **name**: endpoint
  - **shape**: "/v1/chat/completions" | "/v1/embeddings"
  - **note**: must match url in JSONL
  - **name**: completion_window
  - **shape**: "24h".."336h"
  - **note**: max wait
  - **name**: metadata
  - **shape**: {"ds_name":<=100,"ds_description":<=200}
  - **note**: optional labels
  - **name**: custom_id
  - **shape**: unique string per line
  - **note**: joins results to input
  - **name**: enable_thinking
  - **shape**: boolean at body top level
  - **note**: not inside extra_body; on by default for qwen3.5-3.8
- **constraints**:
  - Singapore and Beijing only.
  - 50k requests / 500MB per file / 1MB per line; one model per file.
  - Status: validating -> in_progress -> finalizing -> completed; terminal failed/expired/cancelled.
  - No streaming, no interactive round trip, no tool loop; results hours later.
  - Batch discount cannot stack with cache or other discounts.
  - Result files contain no reasoning_content even with thinking on.
  - Dry run: model batch-test-model, endpoint /v1/chat/ds-test, 1MB/100 lines/2 concurrent, no inference cost.
  - Rate limits: create 1000/min (1000 concurrent), list 100/min; tasks queryable 30 days; 10,000 files / 100GB per account.
- **billing**: 50% of realtime input and output price; only successful requests billed; completed requests before cancel still billed.
- **relevance**: Unusable for the live loop. Good for offline transcript scoring, bulk classification, corpus embeddings, nightly evals — dry-run model plus 50% discount beats looping realtime calls.

### C5. Tool-calling / multimodal / integrations (5 pages + Token Plan supplements)


### Image search
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/image-search
- **purpose**: Two built-in image-search tools offered by the Responses API: text-to-image search finds images matching a description; image-to-image search finds visually similar images from an input image. Returns a JSON image list plus a model-written analysis.
- **api_surface**: Responses API ONLY (client.responses.create). Not available on Chat Completions.
- **request_shapes**:
  - **variant**: text-to-image
  - **shape**: client.responses.create(model='qwen4-max', input='<text>', tools=[{'type':'web_search_image'}])
  - **notes**: No enable flag, no count/strategy parameter. The model decides whether to search and how many results to return (documented max 100).
  - **variant**: image-to-image
  - **shape**: input=[{'role':'user','content':[{'type':'input_text','text':'...'},{'type':'input_image','image_url':'https://...'}]}], tools=[{'type':'image_search'}]
  - **notes**: image_url must be publicly reachable; the OpenAI SDK cannot pass local file paths. input_text is optional extra context.
- **response_shape**: output[] contains item.type='web_search_image_call' or 'image_search_call' (item.output is a JSON string array of {index,title,url}, item.status e.g. 'completed') plus item.type='message' (text in response.output_text). Usage in response.usage.
- **model_support**:
  - **qwen4-max**: Supported (explicitly named).
  - **deepseek-v4.1-flash-1017**: Not listed anywhere on the page; no documented support.
  - **recommended_models**: Qwen3.7/3.6/3.5-Plus series; qwen4-max, Qwen3.8-Max series, qwen3.7-max-2026-06-08, qwen3.8-27b
  - **other_supported**: Qwen3.8/3.7/3.6/3.5-Flash series (lower quality)
- **constraints**:
  - Regions: Singapore and China North 2 (Beijing) only - both tools.
  - Responses API only; no Chat Completions path.
  - Total tokens for all images + text must stay under the model's max input.
  - The model searches one image at a time but may invoke the tool multiple times per response; number of results is model-chosen, capped at 100.
  - Image formats/sizes follow the vision page limits (see vision entry).
- **billing**:
  - Tool call fee per 1,000 calls: $8 Singapore, $6.881 China North 2 (Beijing).
  - Search results are injected into the prompt, so input tokens rise and are billed at standard model rates.
  - Token Plan: built-in tools are billed per successful invocation and deducted from plan Credits (no separate per-1k price documented for Token Plan).
- **streaming_events**: response.output_item.added -> response.output_item.done (parse event.item.output as JSON) -> response.content_part.added -> response.output_text.delta -> response.completed (usage).
- **harness_relevance**:
  - Cannot be turned on inside our Chat Completions agent loop: it is Responses-API-only, same structural blocker as web_search/web_extractor/code_interpreter.
  - No documented statement that image-search tools can be combined with function tools in the same request; coexistence with function calling is undocumented.
  - If the harness ever moves a path to Responses, image search is a pure server-side tool (no client executor, no schema needed).

### PDF understanding
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/pdf-understanding
- **purpose**: Server-side parsing of PDFs (text + images extracted and fed to the model as input) - no client-side PDF library needed. Usable from Chat Completions, Responses, DashScope, and the Anthropic-compatible API.
- **request_shapes**:
  - **variant**: Chat Completions, URL
  - **shape**: messages=[{'role':'user','content':[{'type':'file','file':{'file_url':'https://...pdf'}},{'type':'text','text':'Summarize this PDF'}]}]
  - **variant**: Chat Completions, Base64
  - **shape**: content=[{'type':'file','file':{'file_data':'data:application/pdf;base64,<b64>','filename':'report.pdf'}},{'type':'text','text':'...'}]
  - **notes**: filename is REQUIRED when file_data is used. Base64 inflates payload ~33% (150MB file -> ~200MB, over the body limit).
  - **variant**: Responses API
  - **shape**: content item type='input_file' with file_url
  - **variant**: Anthropic-compatible
  - **shape**: type='document'; URL -> source.type='url' + url; base64 -> source.type='base64', media_type='application/pdf', data=<b64 without data-URI prefix>
  - **variant**: DashScope
  - **shape**: element in content array containing file_url or file_data
- **parameters_openai_compatible**:
  - **name**: file_url
  - **type**: string
  - **required**: one of file_url/file_data
  - **notes**: Download URL; mutually exclusive with file_data. String only - a list of URLs is NOT supported.
  - **name**: file_data
  - **type**: string
  - **required**: one of file_url/file_data
  - **notes**: data:application/pdf;base64,xxx
  - **name**: filename
  - **type**: string
  - **required**: conditionally (with file_data)
  - **notes**: File name.
  - **name**: file_format
  - **type**: string
  - **required**: no
  - **notes**: Only 'pdf'; defaults to pdf.
- **model_support**:
  - **qwen4-max**: Supported in all four APIs (URL input supported for qwen4 series).
  - **deepseek-v4.1-flash-1017**: Not listed as supported; no documented PDF understanding.
  - **others**: qwen3.8-max, qwen3.8-max-0902, qwen3.8-flash, qwen3.8-27b (qwen3.8-27b only via Chat Completions/DashScope in China North 2)
- **constraints**:
  - Max file size 150 MB; max 256 pages.
  - PDF parsing is slow: first-token timeout up to 300 s; streaming strongly recommended.
  - URL field accepts a single string only (no arrays).
  - Base64 path is bounded by the request body limit.
- **billing**:
  - Parsed text+images count as model input tokens at standard rates.
  - Document parsing fee per page: $0.003 China North 2 (Beijing), $0.0033 Singapore (metering item document_parsing/pdf).
  - Page count reporting: pass top-level include_tool_usage:true (extra_body for the OpenAI SDK; top level for curl) and read usage.x_tools.pdf_page_parser.count (+ .strategy). For qwen4-max Responses read top-level tool_usage.pdf_page_parser.num_requests; for streaming, response.completed.response.tool_usage.
  - Absence of a returned count does NOT mean no parsing fee was charged.
- **harness_relevance**:
  - This is a MESSAGE CONTENT PART, not a tool - it does not occupy the tools array and therefore does not conflict with function calling. Safe to use every turn in the existing Chat Completions loop.
  - Gives 'documents for every task' without any client-side tool: pass a URL and the platform parses it.
  - Practical guards: 256-page/150MB caps, 300 s first-token latency, insert streaming for PDF turns, and expect a small per-page fee on top of tokens.

### Analyze images and videos
**Source:** https://docs.qwencloud.com/developer-guides/multimodal/vision
- **purpose**: Image/video understanding via Chat Completions (and DashScope): description, OCR/extraction, chart and UI understanding, 2D/3D localization, document parsing to QwenVL HTML/Markdown, video event analysis.
- **request_shapes**:
  - **variant**: image URL
  - **shape**: content=[{'type':'image_url','image_url':{'url':'https://...'}},{'type':'text','text':'...'}]
  - **variant**: image base64
  - **shape**: content=[{'type':'image_url','image_url':{'url':'data:image/png;base64,<b64>'}}]
  - **variant**: multiple images
  - **shape**: several image_url objects in the same user content array
  - **variant**: video file
  - **shape**: content=[{'type':'video_url','video_url':{'url':'https://...mp4'},'fps':2},{'type':'text','text':'...'}]
  - **variant**: video as frame list
  - **shape**: content=[{'type':'video','video':['data:image/jpeg;base64,..', ...]}]
  - **variant**: local file
  - **shape**: DashScope SDK only: 'file:///path' in {'image': ...} / {'video': ...}
- **parameters**:
  - **name**: fps
  - **notes**: Frame sampling, 1 frame per 1/fps s; range [0.1,10]; default 2.0.
  - **name**: max_frames
  - **notes**: Frame cap, auto uniform sampling above it; DashScope SDK only.
  - **name**: vl_high_resolution_images
  - **notes**: Boosts visual tokens for detail (older models: fixed 16384-token policy, max_pixels ignored). For qwen4-max an explicitly supplied max_pixels REMAINS effective even when true.
  - **name**: max_pixels
  - **notes**: Upper pixel bound. qwen4-max default 16,777,216 when detail='high', else 2,621,440.
  - **name**: min_pixels
  - **notes**: Lower bound; qwen4-max default 65,536 (other Qwen3.x default 4*32*32).
  - **name**: detail
  - **notes**: 'high' selects the larger default pixel budget on qwen4-max.
- **limits**:
  - **image**:
    - Min 10 px per side; aspect ratio long:short <= 200:1.
    - Recommended <= 8K (7680x4320); oversized images risk timeouts and are auto-scaled.
    - Formats below 4K: BMP, JPEG, PNG, TIFF, WEBP, HEIC. Between 4K and 8K: only JPEG/JPG/PNG.
    - Total request body <= 128 MiB (OpenAI-compatible/DashScope) or 64 MiB (Anthropic-compatible); cannot be raised by plan tier.
    - Per image: <= 200 MiB by public URL; Base64 encoded string <= 50 MiB (32 MiB on Anthropic).
    - Count: qwen4-max up to 2,048 images (URL/local); most other Qwen3.x/VL 256; Base64 max 250.
  - **video**:
    - URL <= 2 GB (Qwen3-VL), 1 GB (qwen3-vl-plus), 150 MB other models.
    - Frame lists: 4-512 images for Qwen3-VL/Qwen2.5-VL, 4-80 for other models.
    - qwen4-max video total_pixels max 268,435,456.
  - **tokens**: Image tokens = ceil-scaled h*w/1024 + 2 on qwen4/3.x (32x32 px per token); 28x28 for Qwen2.5-VL/QVQ.
- **model_support**:
  - **qwen4-max**: Vision supported (model page capability table: Image understanding yes, Video understanding yes). Token Plan Individual table lists 'visual understanding'.
  - **deepseek-v4.1-flash-1017**: Vision supported. The DeepSeek third-party page states deepseek-v4.1-flash and -1017 'have native visual understanding and accept both text and image input', passed as image_url content blocks over the OpenAI-compatible API; function calling also marked supported. Token Plan Individual lists it as 'Reasoning, visual understanding, text generation'.
- **constraints**:
  - Public URLs must return Content-Length AND Content-Type headers, else the download fails ('Failed to download multimodal content', InvalidParameter).
  - OSS internal endpoints (-internal) are unreachable; use public/presigned URLs.
  - Thinking defaults: off for qwen3-vl-plus and qwen3.6-flash, on for Qwen3.5 and later series; -thinking variants always think.
  - Text files cannot be read directly - convert to images (pdf2image) or use PDF understanding.
  - Non-streaming calls can hit a 300 s server timeout (response header x-dashscope-partialresponse:true); SDK client timeout may need raising (client.with_options(timeout=1800)).
  - Qwen4-Max uses the DashScope multimodal endpoint even for text-only input.
- **billing**: Pure token billing: input = text tokens + image/video-derived tokens; output includes thinking tokens. No per-image surcharge documented.
- **vision_400_diagnosis** *(⚠️ SUBAGENT-LOCAL, UNVERIFIED: the 401/placeholder-key observation below was made in the reader's own sandbox env and is contradicted by main-thread probes A1–A11, which authenticated successfully with the real key on the same endpoint. Treat this block as a hypothesis list, not findings; the vision 400 was never reproduced in this study.)*:
  - **observed_error_fragment**: 400 'supported AP...' (full string not captured by the caller)
  - **documented_400s_on_this_topic**:
    - 'input content must be a string.' - a text-only model received array content.
    - 'The provided messages input is invalid ... [Unexpected item type in content]' - content array item has an unsupported/missing type.
    - 'Failed to download multimodal content.' - URL missing Content-Type/Content-Length or unreachable.
  - **exact_string_search**: The literal 'supported AP' string does not appear in /api-reference/preparation/error-messages or the Token Plan FAQ; not resolvable from docs text.
  - **runtime_finding**: This environment routes AUXILIARY_VISION_MODEL=deepseek-v4.1-flash-1017 at the token-plan base URL. Per docs that model DOES accept images, so model capability is probably not the blocker.
  - **live_probe**: Attempted a direct image probe against token-plan /chat/completions for deepseek-v4.1-flash-1017 and qwen4-max; both returned 401 invalid_api_key because the sandbox env key is a placeholder (value 'qwen4-max'), so the failure could not be reproduced or confirmed.
  - **most_likely_causes_to_check**:
    - Content shape: image sent as {'type':'image'} or a bare string/nested object instead of {'type':'image_url','image_url':{'url':...}} (the Anthropic-style 'image' block is only valid on the Anthropic endpoint).
    - Key/endpoint pairing: Token Plan sk-sp- keys work only with token-plan.maas.qwencloudapi.com; pay-as-you-go sk- keys only with <region>.maas.qwencloudapi.com.
    - Client-side modality declaration: some harnesses/proxies strip or reject image parts unless the model is declared with input modalities ['text','image'] (docs document this exact failure for OpenCode/OpenClaw).
- **harness_relevance**:
  - Vision is a content part, not a tool: no conflict with function calling in Chat Completions.
  - Fix path is cheap: keep the same auxiliary model, correct the content block shape and endpoint/key pairing; if the harness enforces modality metadata, declare image input for both qwen4-max and deepseek-v4.1-flash-1017.
  - Cost control: cap images for qwen4-max at detail='high' (16.7M px) only when OCR-grade detail is needed; otherwise the 2.62M px default is far cheaper.

### Monitoring alerts
**Source:** https://docs.qwencloud.com/developer-guides/integrations/alerts
- **purpose**: Console-configured alert rules over model API metrics with email notifications (Settings > Alerts).
- **configuration**:
  - **step1_basic**:
    - **Alert Name**: max 50 chars
    - **Alert Template**: preconfigured template or custom
    - **Model Selection**: up to 10 models
  - **step2_settings**:
    - **Alert Level**: Info | Critical
    - **Alert Content**: message template; variables {{$tags.model}}, {{$tags.workspace_id}}, {{printf "%.2f" $value}}
    - **Duration**: fire immediately or only when a condition holds
    - **Check Cycle**: seconds, default 60
  - **step3_notification**:
    - **Alert Notification**: email address(es)
    - **Time Window**: active hours, default 00:00-23:59
    - **Escalation**: notify once, or repeat until resolved
- **management**: Rules tab: search by name/ID, filter All/Active/Inactive, Start/Stop/Edit/Delete. Templates tab: reusable rule strategy + metric. History tab: alert instances (level, time, count, rule, status, target) and per-alert notification delivery history.
- **constraints**:
  - Available ONLY in Singapore; the menu is hidden in Beijing, Frankfurt, Hong Kong, Tokyo, US (Virginia).
  - Notification channel documented is email only - no webhook, Slack, PagerDuty, or API documented.
  - No explicit metric catalog on the page (metrics are chosen via template/custom rule); no programmatic alert CRUD documented.
- **billing**: Not documented; console feature, no charge mentioned.
- **model_support**: Not model-specific; monitors any of up to 10 selected models.
- **harness_relevance**:
  - Usable as a coarse safety net for API-side health (error-rate/latency/quota style rules) if the account is viewed in Singapore.
  - Cannot be wired into our own alerting pipeline (email-only, console-only), and it monitors platform metrics - not our agent-loop failures.
  - Because Token Plan usage is excluded from Analytics (see mlops entry), confirm separately whether these rules see Token Plan traffic before relying on them.

### MLOps & observability
**Source:** https://docs.qwencloud.com/developer-guides/integrations/mlops-observability
- **purpose**: Console Analytics for pay-as-you-go usage: token consumption, request counts, latency, success rate, per-model performance, and request-level logs.
- **surface**: https://home.qwencloud.com/analytics/pay-as-you-go/usage (Usage + Logs tabs); request logs at /analytics/pay-as-you-go/request-logs.
- **filters**:
  - Time range
  - Models
  - API Keys
  - Granularity (By Day / By Hour)
- **metrics**:
  - Tokens - total token consumption
  - Count - total API requests
  - Seconds - duration-billed models (audio/video)
  - Characters - character-billed models
  - API Calls - total call count
  - Charts: requests, average TTFT, average latency, success rate over time
  - Per-model table: model code, average TPM and RPM, total and successful requests, average success rate, average TTFT, average latency
- **request_logs**:
  - **retention**: 14 days
  - **scope**: current workspace + region
  - **columns**:
    - Request ID
    - Timestamp
    - Model
    - Source (API vs web)
    - API Key + description
    - Usage (total/input/output)
    - TTFT
    - Latency
    - Status
  - **status_buckets**:
    - Canceled (0)
    - Success (200)
    - Client Error (4XX)
    - Server Error (5XX)
  - **json_fields**:
    - request_id
    - start_time / start_unix_timestamp
    - model
    - status_code
    - duration
    - first_output_duration
    - usage{input_tokens,output_tokens,total_tokens,reasoning_tokens,cached_tokens}
    - workspace_id
    - apikey_id
    - uid
    - client_ip
    - region
    - source
    - channel
    - extras{protocol,sub_protocol,model_type,encrypt}
  - **exclusions**: No HTTP headers, no request body (prompts/images/audio), no response body, no error code or error message. Export available for offline analysis.
- **constraints**:
  - Pay-as-you-go usage ONLY - Token Plan and other subscription usage is explicitly excluded.
  - Logs are workspace- and region-scoped; workspace_id appears only in Details > JSON.
  - Because error codes/messages are absent, client-side capture is mandatory for debugging.
- **billing**: Observability only; cost figures live in Billing, not here.
- **model_support**: All models; vision-understanding tokens are counted under LLM token billing.
- **harness_relevance**:
  - Primary tool for post-hoc debugging with Request ID, latency, TTFT, token counts, status bucket.
  - Useless for our Token Plan spend: excluded by design - use the Token Plan console (home.qwencloud.com/analytics/token-plan) for Credits/usage.
  - Support-ticket recipe documented: Request ID + workspace_id + region/model/time + status + client error code/message + minimal repro; enable DASHSCOPE_LOGGING_LEVEL=debug client-side.

### C6. Tool-calling core + streaming/connection (4 pages, earlier batch)


### Connect to MCP servers
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/mcp
- **id**: mcp
- **api_surface**:
  - **responses_api_only**: True
  - **verbatim**: MCP is available through the Responses API only.
  - **chat_completions_path**: none documented
  - **server_side_execution**: Yes. QwenCloud executes the MCP session itself: you pass an MCP server descriptor in tools and the model calls its tools; the doc's flow requires no client-side tool loop, no tool_calls round-trip and no local dispatch. The only client work is collecting the response (and streaming events).
  - **call_shape**: client.responses.create(model=..., input=..., tools=[mcp_tool])
- **request_shape**:
  - **tool_object**:
    - **type**: mcp
    - **server_protocol**: sse
    - **server_label**: fetch
    - **server_description**: optional; recommended to improve call accuracy
    - **server_url**: https://mcp.api-inference.modelscope.net/xxx/sse
    - **headers**: optional; e.g. Authorization bearer token for the remote MCP platform
  - **parameters_table**:
    - **name**: type
    - **required**: True
    - **description**: Set to "mcp".
    - **name**: server_protocol
    - **required**: True
    - **description**: Communication protocol with the MCP server. Currently only "sse" is supported.
    - **name**: server_label
    - **required**: True
    - **description**: Label name of the MCP server, used to identify the service.
    - **name**: server_description
    - **required**: False
    - **description**: Description of the server's features; recommended for call accuracy.
    - **name**: server_url
    - **required**: True
    - **description**: Endpoint URL of the MCP server.
    - **name**: headers
    - **required**: False
    - **description**: Request headers when connecting, e.g. Authorization.
  - **limits**: Supports MCP servers using the SSE protocol. Maximum 10 MCP servers per request.
  - **auth**: Per-server remote auth via the 'headers' object (e.g. Authorization token issued by the MCP platform, ModelScope in the example). No separate QwenCloud-side MCP auth object, no OAuth/token-exchange flow documented, no per-tool approval parameter documented (approval flow is documented only for Qwen3.8-Omni-Flash-Realtime on the function-calling page).
- **supported_models_verbatim_list**:
  - Qwen-Max: qwen4-max, Qwen3.8-Max series, Qwen3.7-Max series
  - Qwen-Plus: Qwen3.7-Plus series, Qwen3.6-Plus series, Qwen3.5-Plus series
  - Qwen-Flash: qwen3.8-flash, Qwen3.7-Flash series, Qwen3.6-Flash series, Qwen3.5-Flash series
  - Qwen3.8 open-source series
  - Qwen3.6 open-source series (excluding qwen3.6-27b)
  - Qwen3.5 open-source series
- **model_flags**:
  - **qwen4-max**: SUPPORTED (explicitly named first in the Qwen-Max line of the Supported models section).
  - **deepseek-v4.1-flash-1017**: NOT LISTED. Absent from the supported-models list; treat as unsupported until tested. Not covered by any third-party-model clause on this page.
- **constraints_and_exclusivity**:
  - **with_function_calling**: NOT DOCUMENTED either way. The page never says whether a tools array may mix {"type":"mcp"} with {"type":"function"} in one Responses request, and gives no error semantics for doing so. Unlike the code_interpreter doc (which states mutual exclusivity with function calling), no such rule appears here.
  - **with_web_search_web_extractor_code_interpreter**: NOT DOCUMENTED. No coexistence or exclusion statement for built-in tools; no mention of enable_search, web_extractor or code_interpreter on this page.
  - **client_plumbing**: Because execution is server-side, an MCP tool call does not surface as a client tool_calls round-trip; the model's answer already contains the tool results. This is the structural difference from function calling.
  - **protocol**: SSE only; streamable-HTTP / stdio MCP transports are not supported.
- **streaming**:
  - **supported**: True
  - **why**: MCP tool calls may involve multiple interactions with external services; enable streaming for real-time intermediate results.
  - **shape**: stream=True plus response event handling
  - **events_used_in_example**:
    - response.content_part.added
    - response.output_text.delta (event.delta)
    - response.completed (event.response.usage)
  - **required_for_mcp**: False
- **billing**:
  - **verbatim**: Two types of charges apply when using MCP: Model inference fees (billed based on the model's token usage); MCP server fees (subject to the billing rules of each MCP server provider).
  - **platform_mcp_surcharge**: None stated. No per-call/per-server QwenCloud MCP fee is documented on this page.
  - **tool_schema_tokens**: Not addressed here (the function-calling page states tool descriptions bill as input tokens).
- **rate_limits_or_latency**: None stated beyond the 10-server-per-request cap.
- **data_quality_warning**: The page's own sample output blocks are model-generated text that quotes an older support matrix ('Qwen3.7-Max series' only) and asserts MCP is Responses-only. The authoritative Supported models section above supersedes them and includes qwen4-max. Do not treat the sample output as the spec.

### Function calling
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/function-calling
- **id**: function-calling
- **api_surface**:
  - **chat_completions**: primary path; tool_calls on the assistant message; role="tool" messages carry results
  - **responses_api**: supported; tool calls appear as function_call items in output[], results returned as function_call_output items
  - **client_executes_tools**: True
- **request_shape_chat_completions**:
  - **tool_object**:
    - **type**: function
    - **function**:
      - **name**: get_current_weather
      - **description**: Useful when you want to check the weather for a specific city.
      - **parameters**:
        - **type**: object
        - **properties**:
          - **location**:
            - **type**: string
            - **description**: City or county, such as Singapore or New York.
        - **required**:
          - location
  - **field_notes**:
    - **type**: Always "function".
    - **function.name**: Must match the function your application executes.
    - **function.description**: Drives tool selection.
    - **function.parameters**: JSON Schema object; omit if the function takes no input.
    - **function.parameters.properties**: Each key is a parameter name.
    - **function.parameters.required**: Array of required parameter names.
  - **tool_result_message**:
    - **role**: tool
    - **tool_call_id**: <tool_call.id>
    - **content**: <string result>
  - **assistant_message_replay**: Append response.choices[0].message (with tool_calls) to messages before appending tool results; set content to "" when None.
- **request_shape_responses_api**:
  - **tool_object**: flat: {type:"function", name, description, parameters} — no nested 'function' wrapper
  - **call_item**:
    - **type**: function_call
    - **id**: fc_12345
    - **call_id**: call_xxx
    - **name**: get_current_weather
    - **arguments**: {"location": "Singapore"}
  - **result_item**:
    - **type**: function_call_output
    - **call_id**: <call_id>
    - **output**: <string or content array>
  - **content_array**: output may be a content array of input_text / input_image items; an image URL passed as a plain string is treated as text, not parsed as an image.
- **control_parameters**:
  - **parallel_tool_calls**: default true; set explicitly with parallel_tool_calls=True/False. kimi-k3 ignores it (false may still return multiple tool_calls) — iterate all returned calls.
  - **tool_choice_default**: auto
  - **tool_choice_forced_function**: {"type":"function","function":{"name":"get_current_weather"}} — skips selection, always calls that function
  - **tool_choice_required**: "required" forces at least one call; NOT supported by Qwen series models (non-thinking: not guaranteed; thinking: unsupported). Doc's example uses kimi/kimi-k3 for this.
  - **tool_choice_none**: "none" (or omitting tools) blocks all tools
  - **thinking_mode_rule**: qwen4-max and qwen3.8-max enable thinking by default; thinking mode supports tool_choice only "auto" or "none". To force a specific tool you must first set extra_body={"enable_thinking": false}.
  - **summarization_rule**: Remove tool_choice when asking the model to summarize tool outputs, otherwise the API returns tool_calls again instead of prose.
  - **reasoning_replay_rule**: With enable_thinking=True the assistant message carries reasoning_content before tool_calls and you MUST include reasoning_content when passing that assistant message back in later requests.
  - **other_provider_quirks**: GLM series need extra_body={"tool_stream": True} or no tool_calls are returned (glm-5.3 defaults true).
- **supported_models**:
  - **verbatim**: All general-purpose text generation models support function calling, including third-party models (DeepSeek, Kimi, GLM, MiniMax) and the Qwen3.8 open-source series (qwen3.8-2.4t-a95b).
  - **qwen4-max**: Used in every Chat Completions example; also used in the Responses API example. Supported.
  - **deepseek-v4.1-flash-1017**: Covered only by the blanket 'third-party models (DeepSeek...)' clause; the exact model id does not appear on this page. Function calling is supported for the DeepSeek family, but per-model confirmation for this id must come from the model list page or a live probe.
- **constraints_and_exclusivity**:
  - **with_builtin_tools**: No coexistence statement on this page for web_search / web_extractor / code_interpreter. The code_interpreter exclusion is documented on its own page (mutually exclusive with function calling).
  - **tool_choice_conflict_with_thinking**: Forcing a named tool requires enable_thinking=false on qwen4-max.
  - **tool_count**: Best practice: no more than 20 tools passed to the model; pre-filter large registries with a routing layer.
  - **safety**: read-only tools by default; human confirmation for irreversible write actions; per-tool timeouts and fallbacks.
- **streaming**:
  - **supported_chat_completions**: True
  - **supported_responses_api**: True
  - **delta_semantics**: Tool function name arrives in the first chunk; arguments arrive incrementally across subsequent chunks and must be concatenated per tool_calls[index] before json.loads.
  - **aggregation_code**: tool_calls[call_index].function.arguments += tool_call_chunk.function.arguments (arguments may be None; coerce to "")
  - **second_call**: Replace the assistant message's tool_calls field with the aggregated object.
  - **thinking_plus_tools**: With enable_thinking=True the stream has three phases: reasoning_content, then tool_call deltas, then (after results are sent back) the final answer.
  - **omni_special_case**: Qwen3.5-Omni / Qwen3-Omni-Flash require stream=True for the tool-selection phase and recommend modalities=["text"].
- **billing**:
  - **verbatim**: In addition to tokens in the messages array, tool descriptions also count as input tokens and are billed as part of the prompt.
  - **implication**: A large tool registry is a per-turn cost on every request, not a one-time cost.
- **rate_limits_or_latency**: None stated. Latency guidance is indirect: each tool turn is a full extra model round-trip, and the doc recommends per-step timeouts plus user-visible progress messages.

### Connection reuse
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/connection-pooling
- **id**: connection-pooling
- **api_surface**:
  - **nature**: CLIENT-SIDE HTTP guidance only. There is no server-side 'connection pooling' product feature, no pool id, no session affinity, no API parameter. The page documents SDK/httpx configuration for reusing TCP connections.
  - **scope**: DashScope SDK (Java, Python). The OpenAI-compatible client is covered only insofar as Python's dashscope.Client accepts a custom httpx client.
  - **no_model_specifics**: No model matrix; examples use qwen-plus. Nothing about qwen4-max, deepseek-v4.1-flash-1017, tool calling or streaming.
- **java_sdk_parameters**:
  - **name**: connectTimeout
  - **default**: 120 s
  - **note**: Shorten in low-latency scenarios.
  - **name**: readTimeout
  - **default**: 300 s
  - **note**: 
  - **name**: writeTimeout
  - **default**: 60 s
  - **note**: 
  - **name**: connectionIdleTimeout
  - **default**: 300 s
  - **note**: Extend under high concurrency to avoid reconnect churn.
  - **name**: connectionPoolSize
  - **default**: 32
  - **note**: Too few causes blocking/timeouts/reconnects; too many overloads the server.
  - **name**: maximumAsyncRequests
  - **default**: 32
  - **note**: Global concurrent-request cap; must be <= connectionPoolSize or requests block.
  - **name**: maximumAsyncRequestsPerHost
  - **default**: 32
  - **note**: Must be <= maximumAsyncRequests.
- **python_sdk_parameters**:
  - **mechanism**: Pass a custom httpx.Client / httpx.AsyncClient into dashscope.Client / dashscope.AsyncClient via http_client=.
  - **httpx_Limits**:
    - **name**: max_connections
    - **default**: None (unlimited)
    - **name**: max_keepalive_connections
    - **default**: None (unlimited)
    - **name**: keepalive_expiry
    - **default**: 5.0 s
  - **recommended_values_in_example**: max_connections=100, max_keepalive_connections=30
  - **lifecycle**: Use the with statement / close the client in finally; create one client and reuse it across calls.
- **what_a_long_running_harness_should_do**:
  - Create one process-wide HTTP client at startup and reuse it for every turn; never construct a client per request.
  - Size max_connections / max_keepalive_connections to peak concurrent agent sessions plus headroom; keep keepalive_expiry comfortably above inter-turn gap for idle sessions.
  - For SSE streaming, keep the read timeout generous (default 300 s non-streaming ceiling) and disable intermediary buffering (see streaming page: proxy_buffering off).
  - Use the async client for concurrent sessions (asyncio/FastAPI) and the sync client otherwise; the page recommends exactly this split.
  - Monitor file descriptors under high concurrency.
- **constraints_and_exclusivity**: None. Orthogonal to tool/API semantics; applying it cannot break function calling.
- **billing**: None. No charge or quota tied to connection reuse.
- **rate_limits_or_latency**: No quota numbers. Only the qualitative warning that undersized pools cause blocking and timeouts and oversized pools overload the server. Note for this stack: an OpenAI-compatible client on the token-plan host has no documented pool toggle — equivalent behavior comes from httpx limits on the underlying transport.

### Streaming output
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/streaming
- **id**: streaming
- **api_surface**:
  - **chat_completions**: True
  - **responses_api**: True
  - **dashscope**: True
- **enable_streaming**:
  - **request**: stream=True
  - **usage**: stream_options={"include_usage": True}
  - **usage_semantics**: No usage by default; with stream_options the token counts appear in the LAST chunk only, on a chunk whose choices array is empty and whose usage field is populated.
  - **consumer_pattern**: if chunk.choices: read delta; elif chunk.usage: read totals
  - **incremental_output**: The term/parameter 'incremental_output' is NOT used on this page. Streaming deltas are the default and only described behavior; there is no incremental_output flag to set in the OpenAI-compatible path.
- **wire_format**:
  - **protocol**: SSE; each event is a 'data:' line containing one JSON chunk
  - **terminator**: data: [DONE]
  - **example_lines**:
    - data: {"choices":[{"delta":{"content":"I am"},...,"finish_reason":null}],...}
    - data: {"choices":[{"delta":{"content":""},...,"finish_reason":"stop"}],...}
    - data: [DONE]
  - **finish_reason**: null on intermediate chunks; "stop" on the final content chunk
- **thinking_streaming**:
  - **field**: delta.reasoning_content
  - **pattern**: two-phase: phase 1 reasoning_content deltas, phase 2 content deltas; check hasattr(delta, 'reasoning_content') because the field is absent on non-thinking responses
  - **with_tool_calls**: three phases: thinking tokens, then tool call deltas, then (after you send tool results) the final answer
- **tool_call_streaming**:
  - **shape**: delta.tool_calls[i].function.arguments is a partial JSON string; accumulate per tc.index
  - **rule**: Accumulate all fragments per tool call index, then json.loads the complete string. Function name arrives in the first chunk only.
  - **responses_api_variant**: also documented (separate tab) — same accumulate-then-parse requirement
- **operational_notes_verbatim_paraphrase**:
  - Nginx proxy: set proxy_buffering off or SSE events will buffer.
  - High concurrency: size the connection pool, monitor file descriptors.
  - Web frontend: use ReadableStream + TextDecoderStream.
  - Streaming does not affect response quality.
- **streaming_only_models**:
  - **verbatim**: Qwen3 open-source models, QwQ (commercial and open-source), QVQ, Qwen3.5-Omni, and Qwen3-Omni-Flash only support streaming output. Non-streaming calls to these models will fail or return empty content.
  - **qwen4-max**: Not in the streaming-only list; both modes available.
  - **deepseek-v4.1-flash-1017**: Not mentioned on this page at all; no streaming-only restriction stated.
- **compatibility**:
  - **verbatim**: Both support JSON Mode, Function Call, and other features with no functional differences.
  - **json_mode_streaming**: stream=true with response_format={"type":"json_object"} works; concatenated output is valid JSON.
  - **timeout_guidance**: Non-streaming calls have a maximum timeout of at least 300 seconds (varies by region and model); the doc recommends streaming to avoid timeout issues.
  - **built_in_tools_requirement**: No statement on this page that web_search, web_extractor, MCP or code_interpreter require streaming. The only streaming-requirement claims are: streaming-only model list above, and (on the function-calling page) Qwen3.5-Omni/Qwen3-Omni-Flash needing stream=True for tool selection; (from the code_interpreter doc, not this page) the chat-completions code_interpreter path requiring streaming.
- **billing**: No streaming-specific fee. Usage is only observable in-stream when stream_options.include_usage is set.
- **rate_limits_or_latency**: No quota numbers. Latency benefit: first token sooner, and non-streaming calls can hit the ~300 s ceiling on long generations.

### C4. Text generation core (5 pages)


### batch
**Source:** https://docs.qwencloud.com/developer-guides/text-generation/batch
- **purpose**: File-based async Batch: one JSONL, each line a full chat/embeddings request, results within 24h, 50% off.
- **shape**: line = {custom_id, method:POST, url:/v1/chat/completions, body:{model,messages,...}}; files.create(purpose=batch) -> batches.create(input_file_id, endpoint, completion_window=24h..336h, metadata ds_name/ds_description) -> poll retrieve() -> files.content(output_file_id).
- **limits**: 50,000 req/file; 500MB total; 1MB/line; single model per file; unique custom_id; 256K context/request for qwen3.8/3.7/3.6/3.5 series and qwen3.7-plus; console max wait 1-14d; list shows last 30d only; dry-run via batch-test-model + /v1/chat/ds-test (100 lines).
- **models**:
  - **qwen4_max**: NOT in the file-Batch list (SG text: qwen3.8-max, qwen-max, qwen3.7-plus, qwen-plus, qwen-flash)
  - **deepseek_v4_1_flash_1017**: not listed at all
  - **caveat**: only the Singapore tab rendered; Beijing list unverified
- **thinking**: qwen3.8/3.7/3.6/3.5 think by default in batch; enable_thinking is a TOP-LEVEL body field (not extra_body) and thinking tokens bill as output; result files NEVER contain reasoning_content even with enable_thinking=true.
- **billing**: 50% of real-time input+output; successful requests only; does not stack with context cache or other discounts.
- **harness**: Unusable for us: not on Token Plan (other hosts, and Token Plan policy forbids non-interactive batch), one-shot only, reasoning stripped so thinking/tool history cannot be replayed, and tools/enable_search/enable_code_interpreter support in batch bodies is undocumented.

### batch chat
**Source:** https://docs.qwencloud.com/developer-guides/text-generation/batch-chat
- **purpose**: Single queued chat request held on an open connection; identical OpenAI-compatible body, only base_url changes; lower price for non-real-time work.
- **shape**: base_url https://batch.dashscope.aliyuncs.com/compatible-mode/v1, timeout 60-3600s; same params as /chat/completions (response_format, tools, enable_thinking).
- **limits**: max synchronous wait 3600s then timeout error; 10,000 pending/model/account; 1,000 QPS or 10,000 calls/10s theoretical.
- **models**:
  - **qwen4_max**: supported (text and vision)
  - **deepseek_v4_1_flash_1017**: not listed
  - **region**: China North 2 (Beijing) only
- **billing**: successful only; list price = real-time with limited-time 50% discount; timeouts/failures free; no context caching.
- **harness**: Hostile to an agent loop: no token streaming, whole answer at the end, 1h connection cap, no prompt cache, Token Plan-ineligible. Offline side jobs only.

### cot summary
**Source:** https://docs.qwencloud.com/developer-guides/text-generation/cot-summary
- **purpose**: Thinking summary + encryption, qwen4-max ONLY. Returns a displayable summary plus encrypted full reasoning so history can be restored without exposing raw CoT; replaces plaintext reasoning when enabled.
- **params**: Chat Completions: enable_thinking=true, thinking_display=summarized, preserve_thinking=true -> summary in choices[i].message.reasoning_content, ciphertext in choices[i].message.encrypted_content. Responses: reasoning.summary=auto. Anthropic: thinking.display=summarized + signature. DashScope: parameters.thinking_display.
- **streaming**: summary deltas, then ONE complete encrypted_content frame (often empty text - keep it, do not make it a separate message), then text/tool calls, then completion; intermediate finish_reason is the string null, final stop; usage is cumulative.
- **constraints**: replay ciphertext byte-identical on every request (no truncate/re-encode/concat); attach it to the assistant message including tool-call turns; ciphertext may be absent (no reasoning or encryption failure) - summary alone cannot restore reasoning and must not be fabricated; retain images/videos separately since only thinking is encrypted.
- **billing**: no surcharge; normal input/output token rules; replayed reasoning bills as input tokens.
- **harness**: Load-bearing. qwen4-max defaults preserve_thinking=true, so the harness must persist reasoning_content (or encrypted_content in summary mode) per assistant turn, tool-call turns included, and resend verbatim. Use thinking_display=summarized to keep transcript size and log exposure down while keeping restore capability.

### structured output
**Source:** https://docs.qwencloud.com/developer-guides/text-generation/structured-output
- **purpose**: Force valid JSON; optional strict JSON Schema.
- **params**: json_object: response_format={type:json_object} + the word JSON must appear in system/user text else 400. json_schema: {type:json_schema, json_schema:{name(<=64, [A-Za-z0-9_-]), description, strict:true, schema:{...}}}. Responses API uses text.format.
- **models**:
  - **qwen4_max**: both modes
  - **deepseek_v4_1_flash_1017**: both modes - explicitly named in the JSON Schema list
- **constraints**: image/video/audio input silently falls back to json_object (schema ignored); do NOT set max_tokens (mid-JSON truncation); 400 on multipleOf, uniqueItems, contains/minContains/maxContains, additionalItems, patternProperties, propertyNames; external $ref accepted but inert; oneOf not exactly-one; validate json_object output yourself.
- **tools_compat**: UNDOCUMENTED - no page says whether response_format composes with a tools array. Only proven pairing is stream=true + json_object. Test before use.
- **billing**: not stated.
- **harness**: Use json_schema for non-agentic extraction/routing/judging calls on both models; never wrap the tool loop in it, and leave max_tokens unset.

### thinking
**Source:** https://docs.qwencloud.com/developer-guides/text-generation/thinking
- **purpose**: Reasoning control; reasoning returned as reasoning_content (Chat Completions/DashScope) or reasoning_text events (Responses).
- **models**:
  - **qwen4_max**: hybrid, thinking ON by default; defaults enable_thinking=true, preserve_thinking=true, reasoning_effort=high, thinking_budget=131072; thinking+answer share up to 262,144 output tokens
  - **deepseek_v4_1_flash_1017**: supports thinking; page lists hybrid-default-on only for deepseek-v4.1-flash / -v4-pro, API reference says the V4 series defaults on - send enable_thinking explicitly; thinking_budget and preserve_thinking are NOT supported for DeepSeek
- **params**: enable_thinking (extra_body in SDK, top-level over HTTP); thinking_budget (qwen4-max 1-262144, default 131072, Chat Completions/DashScope only, not Responses, positive only); reasoning_effort (qwen4-max default high: minimal/low->low, medium/high->high, xhigh/max->xhigh, none=off; effort alone keeps 131072; budget alone maps 1-4096 low / 4097-131072 high / 131073-262144 xhigh; deepseek-v4.1-flash-1017 default high, valid max/high/low, minimal->low, medium/xhigh->high, ultra->max); reasoning_effort and thinking_budget are MUTUALLY EXCLUSIVE on qwen4-max and qwen3.8-max; max_completion_tokens is the recommended cap (262144 thinking / 131072 non-thinking on qwen4-max) because max_tokens is deprecated and on deepseek-v4.1-flash-1017 also caps CoT.
- **tools**: enable_thinking=true + tools array works with no other config; response carries reasoning_content before tool_calls; multi-turn tool flows MUST send reasoning_content back; streaming = thinking tokens, then tool-call deltas, then answer; tool_choice limited to auto/none while thinking is on (forcing a named tool requires enable_thinking=false); Qwen rejects tool_choice=required entirely; parallel_tool_calls defaults true.
- **billing**: thinking tokens bill as output; some hybrids price thinking mode separately; no thinking produced => non-thinking price.
- **conflict**: Page says max_tokens must be in [1,32768] when thinking is enabled, while the API reference gives qwen4-max a 262,144 ceiling - legacy Qwen3 rule. Resolution: never send max_tokens on thinking requests.
- **harness**: Latency is driven by reasoning token volume; stream always and raise client timeout to >=180s.

### multi-turn conversations (fetched by main agent 2026-12-07)
**Source:** https://docs.qwencloud.com/developer-guides/run-and-scale/multi-turn
- **purpose**: Chat API is stateless; client must resend full `messages` history each turn. Responses API offers server-side alternatives.
- **facts**:
  - `previous_response_id`: pass the response top-level `id` (UUID), NOT a message id from `output`. Links full context automatically. **Expires in 7 days.**
  - Conversations API: `client.conversations.create()` then `responses.create(conversation=id, instructions=..., input=...)`. Server manages context; supports manual message add/delete, cross-device continuity.
  - `previous_response_id` and `conversation` are **mutually exclusive** → 400 INVALID_REQUEST if both sent.
  - Conversation object never expires; **message items inside expire after 7 days**. Pass system prompt via `instructions`, not as a conversation item, to avoid expiry loss.
  - Thinking models: general guidance says keep only `content` in history and drop `reasoning_content`; BUT qwen4-max `preserve_thinking=true` (default) expects reasoning replay — see latest-model page. Resolve per-model: qwen4-max keeps reasoning (encrypted CoT summary replay byte-identical), other thinking models drop it.
  - Multimodal: user messages carry content-part arrays (image_url/text). Qwen-VL-OCR and Qwen3-Omni-Captioner are single-turn only.
  - Context strategies: truncation (keep last N rounds), rolling summary (at ~70% context, summarize older half via separate call), vectorized retrieval.
  - Implicit context cache is automatic on supporting Qwen models (Max/Plus/Flash/Coder) — no code change; cuts repeat-input cost.
- **harness_relevance**: Hermes already resends history on Chat Completions (correct). For the Responses helper route, keep `store=false` + stateless single calls; do NOT build on previous_response_id (7-day expiry + retention).


### Web search (chat-side enable_search)
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/web-search
*(read directly by main agent earlier in session; facts reconciled with live probes)*
- **purpose**: server-side web search injected into chat context via `extra_body={"enable_search":true,"search_options":{...}}`.
- **facts**:
  - `search_options`: `search_strategy` turbo|max|agent (agent_max = agent+max on supported models), `forced_search`, `enable_source` (returns search_info sources), `enable_citation`.
  - **qwen4-max chat rejects `agent`/`agent_max` strategy with 400** (live-verified A7).
  - **On Token Plan host the whole mechanism is inert** (live-verified A6) — it fires on pay-as-you-go regional hosts.
  - Pricing payg: $10/1k searches Singapore; $0.573411/1k Beijing/Frankfurt/HK/Tokyo/US-Virginia. Token Plan: Credits per successful invocation (rate unpublished).
  - `usage.plugins.web_search.count` = intent detections, not necessarily billed calls.
- **harness_relevance**: do NOT add enable_search to the Token Plan provider entry; use Responses web_search (helper `search` mode) or Keenable web_search.


### Web scraping / web_extractor
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/web-scraping
*(read directly by main agent earlier in session; facts reconciled with live probes)*
- **purpose**: server-side page-body extraction (`web_extractor`), Responses API (and Anthropic-compatible) only — NOT Chat Completions.
- **facts**:
  - Must be paired with `web_search` in the same request (alone → 400, live-verified A3).
  - Free limited-time (payg); Token Plan Credits per invocation. Extracted page content bills as input tokens (live fetch probe: 65,298 input tokens for one docs page).
  - `usage.tool_usage.web_extractor.num_requests` tracks calls.
- **harness_relevance**: helper `fetch` mode. For routine chat-side research Keenable web_extract remains the default (no Credits).


### Code interpreter
**Source:** https://docs.qwencloud.com/developer-guides/tool-calling/code-interpreter
*(read directly by main agent earlier in session; facts reconciled with live probes)*
- **purpose**: server-side Python sandbox (`code_interpreter` built-in tool).
- **facts**:
  - Documented models: qwen4-max, deepseek-v4.1-flash-1017, kimi-k3.1-pro (capability tables; per-tool DeepSeek breakdown absent).
  - Documented exclusive with client function calling in one request; built-in↔built-in combos allowed (live-verified A5).
  - Output items: `code_interpreter_call` with code + results; `usage.plugins.code_interpreter.count`.
  - Temporarily free (payg); Token Plan Credits per invocation.
  - Chat-side `enable_code_interpreter` flag described for payg hosts; on Token Plan use Responses (live-verified A2/A10).
- **harness_relevance**: helper `code` mode for API-side execution on code tasks; keeps the main FC loop untouched.


## Part D — Harness decisions (our stack)

> **Status: subagent self-reports, subordinate to Part A.** Where any reader claim below conflicts with the live-probe matrix (Part A), Part A wins. Known overrides applied inline: reader-4 `builtin_tools` enable_search claim and reader-0 `web_search: YES` claim are DISPROVED on Token Plan by probes A6/A7.



### reader 1 — harness_implications
- Web fetching for every task: on pay-as-you-go use enable_search/agent_max for search and the free (limited-time) Web Extractor for page bodies, but note Web Extractor is Responses/Anthropic-only — so a Chat Completions harness must either call the extractor via Responses or accept search-result snippets.
- Code interpreter for code tasks: only on the Responses API and only as an alternative to function calling in the same request; on Token Plan it auto-triggers with no configuration, which means zero per-turn control.
- Function calling itself is free of tool fees on pay-as-you-go — the cost is schema tokens plus the extra turns each tool result adds to context, so a 1M-context qwen4-max loop is dominated by input growth, not tool fees.
- Singapore is the wrong region for search-heavy pay-as-you-go work: web search is $10/1k there vs $0.573/1k elsewhere, and free quota plus Token Plan exist only in Singapore.
- deepseek-v4.1-flash-1017 as aux is cheap off-peak (22:00-08:00 UTC+8, $0.15/$0.6) and 4-7x cheaper than qwen4-max; its dated snapshot has no free quota, the undated alias does.
- Never set provider: anthropic for qwen4-max (400); keep provider: custom and api_mode default.
- Do not run scheduled/production automation on Token Plan Individual — policy prohibits it; use Team Edition or a regional pay-as-you-go key.

### reader 3 — harness_recommendations
- **area**: caching
- **action**: prompt_cache_breakpoint after system+tool block; prompt_cache_options {"mode":"implicit","ttl":"1h"}; keep prefix byte-stable.
- **area**: tool messages
- **action**: Merge consecutive parallel tool results into one tool message with multiple content blocks to stay within the 20-block lookback.
- **area**: long tool calls
- **action**: Keep loop synchronous; implement per-tool timeout and exponential backoff in-harness.
- **area**: moderation
- **action**: Add non-retryable 400 branch for data_inspection_failed / ip_infringement_suspect; degrade, optionally one redacted retry.
- **area**: cost
- **action**: Cap max_tokens, disable thinking where unneeded, route classification/extraction to flash tier; batch only offline.
- **area**: latency
- **action**: Stream and measure TTFT; append-only history; never mutate tool schemas between turns.
- **area**: prime mode
- **action**: Do not switch main model; only test glm-5.2-fast-preview as aux/fallback after verifying tool_calls.

### reader 4 — harness_decisions
- **qwen4_max**: enable_thinking=true, reasoning_effort=high (low for latency-critical tool turns; medium aliases to high), never thinking_budget alongside it, max_completion_tokens instead of max_tokens, preserve_thinking=true, persist reasoning_content per assistant message.
- **deepseek_v4_1_flash_1017**: explicit enable_thinking, reasoning_effort in {low,high,max} default high, no thinking_budget, max_completion_tokens only.
- **tool_choice**: auto only on both models while thinking is on.
- **streaming**: parse reasoning_content deltas, aggregate tool_calls[i].function.arguments by index, parse JSON only after the stream ends, never re-sum cumulative usage.
- **batch**: not reachable under Token Plan; skip.
- **builtin_tools**: tools[].type only accepts function; built-ins are extra_body booleans on the same request (enable_search with search_options.forced_search/search_strategy turbo|max|agent, enable_code_interpreter), so they can sit alongside a tools array; agent search strategy excludes qwen4-max. **[DISPROVED on Token Plan by probe A6: chat-side enable_search is silently ignored there (200 OK, no search context injected); this describes pay-as-you-go regional hosts only. On Token Plan use the Responses tools array — probes A1/A2/A4/A5.]**

### reader 0 — synthesis
- **constraint**: Harness must keep function calling active on every turn, on an OpenAI-compatible Chat Completions loop.
- **main_chat_completions_route**:
  - **qwen4-max**:
    - **function_calling**: YES — native, primary documented path. Keep tools=[{type:function,...}] every turn.
    - **web_search**: **NO on Token Plan** — probe A6 shows chat-side enable_search is silently ignored (200 OK, no search context); A7: agent_max → 400 "does not support the 'agent' search strategy". Use Responses web_search (helper `search` mode). The enable_search mechanism works only on pay-as-you-go regional hosts. [Original reader claim "YES via extra_body" overridden by live probe.]
    - **streaming**: YES, optional; use stream_options.include_usage for per-turn cost accounting.
    - **connection_reuse**: YES, purely client-side and always safe.
    - **mcp**: NO — Responses API only.
    - **web_extractor**: NO — Responses API / Anthropic web_fetch only.
    - **code_interpreter**: NO on two counts: qwen4-max is not on the chat-completions code_interpreter model list, and code_interpreter is mutually exclusive with function calling.
  - **deepseek-v4.1-flash-1017**:
    - **function_calling**: YES by family (page covers 'third-party models (DeepSeek...)'); exact id not printed on the page — confirm with a probe.
    - **web_search**: Not established by these four pages; carry over whatever the search page said for this model rather than assuming parity with qwen4-max.
    - **streaming**: Unrestricted; not in the streaming-only list.
    - **mcp**: NO / unsupported — not in the MCP supported-models list.
    - **web_extractor**: NO on chat completions (API-surface restriction, independent of model).
    - **code_interpreter**: Not available on the chat-completions route (that path is Qwen3.7-Max/Qwen3.5-Plus only); and mutually exclusive with function calling anyway.
  - **safe_default**: tools=[functions...] + optional extra_body enable_search + optional stream. Nothing in these four pages conflicts with that combination.
- **separate_responses_api_route**:
  - **what_it_buys**:
    - MCP servers, executed server-side (up to 10 SSE servers per request)
    - web_extractor
    - code_interpreter (qwen4-max and deepseek-v4.1-flash-1017 both supported there)
  - **model_coverage**:
    - **qwen4-max**: MCP yes (explicitly listed); web_extractor and code_interpreter yes per their own pages.
    - **deepseek-v4.1-flash-1017**: code_interpreter yes; MCP NOT listed; web_extractor model coverage not stated on these pages.
  - **function_calling_shape_change**: Tools become flat ({type,name,description,parameters}) and calls arrive as function_call items in output[] with results returned as function_call_output. An OpenAI-compatible harness needs a translation layer, not just a base_url swap.
  - **open_question**: Whether MCP tools and function tools may coexist in one Responses request is undocumented on the MCP page. Treat mixing as unverified; the safe design is a separate Responses route for MCP-only turns and the existing Chat Completions route for function-tool turns.
- **incompatible_or_forbidden**:
  - code_interpreter + function calling in the same request (documented mutual exclusivity on the code_interpreter page) — blocks it on both routes.
  - code_interpreter on Chat Completions for qwen4-max or deepseek-v4.1-flash-1017 — model not on that path's list.
  - web_extractor on Chat Completions for any model — no chat-completions surface exists.
  - MCP on Chat Completions for any model — Responses only.
  - tool_choice='required' with Qwen series models (qwen4-max included), and any forced named tool while thinking mode is on — must set enable_thinking=false first.
  - MCP for deepseek-v4.1-flash-1017 — not in the supported list.
- **harness_recommendations**:
  - Keep the Chat Completions loop as the only always-on path; enable web_search there via extra_body and never via the tools array.
  - Do not attempt to route MCP through the compatible-mode chat client: it needs client.responses.create on the same base_url and a different message/tool schema.
  - If MCP or web_extractor or code_interpreter is needed, build a second route that is only entered on turns where function calling can be dropped (code_interpreter) or is expressed in Responses format (MCP/web_extractor).
  - Reuse one httpx client process-wide with explicit Limits; this is the only 'pooling' available and it is entirely client-side.
  - Always set stream_options.include_usage on streamed turns to keep token accounting; parse the final choices-less chunk.
  - Aggregate tool_call argument deltas per index before JSON parsing; never parse a mid-stream fragment.
  - Echo reasoning_content back on assistant messages when thinking is enabled, or the next turn's tool call degrades.
  - Cap the registered tool set near 20 and keep descriptions short — they bill as input tokens every turn.
- **documentation_gaps**:
  - MCP page: no statement on mixing mcp and function tools in one request; no error code for doing so.
  - MCP page: no deepseek coverage at all; no per-tool approval or allow-list parameter.
  - MCP page: no latency or timeout guidance for multi-hop MCP sessions.
  - Streaming page: no mention of deepseek-v4.1-flash-1017 or qwen4-max streaming quirks; no 'incremental_output' parameter described for the OpenAI-compatible path.
  - Connection pooling: nothing OpenAI-client-specific; the token-plan host's transport limits are undocumented.
  - Streaming page: does not state whether web_search / MCP / web_extractor require stream=True (only code_interpreter's chat path is known to from its own page).

### Main-agent wiring decision (verified)
- **Fetch for every task:** keep Keenable `web_search`/`web_extract` as the chat-side default (already wired, no Credits). QwenCloud Responses `search`/`fetch` modes are the API-side plane and the fallback when Keenable fails.
- **Code tasks API-side:** `qwen_responses.py code "task" [--search]` — server-side sandbox, no local execution risk, no FC conflict. Verified twice (A2, A10).
- **No config change to the main provider:** chat-side enable_search/enable_code_interpreter flags are inert on Token Plan; adding them buys nothing and agent_max variants 400.
- **Thinking settings (qwen4-max main):** enable_thinking=true, reasoning_effort high (low for latency-critical tool turns), never thinking_budget alongside reasoning_effort, max_completion_tokens (not max_tokens), preserve_thinking=true, replay reasoning_content byte-identical. tool_choice auto/none only while thinking on.
- **deepseek-v4.1-flash-1017 aux:** explicit enable_thinking, reasoning_effort {low,high,max}, no thinking_budget/preserve_thinking, max_completion_tokens only; flat 1.2M TPM shared account-wide — parallel subagents share that ceiling.
- **Caching:** qwen4-max explicit cache via cache_control ephemeral breakpoints (min 1024 tokens, max 4, 20-block lookback); merge parallel tool results into ONE tool message or cache hits break. SG prices: write-5m $1.875/M, write-1h $3/M, read $0.075/M vs input $1.50/M.
- **Policy guard:** before adding ANY cron/scheduled QwenCloud call, confirm the plan tier; on Token Plan Individual, warn Chris and require explicit opt-in (policy prohibits production automation/batch/scheduled background tasks). Do not silently schedule.
- **Chat-path code_interpreter requires `stream=True`** (per code-interpreter doc, payg hosts); the Responses path used by the helper does not have this requirement.


## Part E — Open questions / unverified (merged)


- No page in this section states the numeric Credits-per-1,000-web-searches rate on Token Plan; the docs only say per-successful-invocation fees are deducted from Credits and that the console's Model usage view is authoritative.

- administration/rate-limits covers pay-as-you-go only; Token Plan limits are described qualitatively (dynamic, non-increasable, tier-based concurrency) with no TPM/RPM figures.

- built-in tool support for deepseek-v4.1-flash-1017 is asserted in the capability tables but there is no per-tool breakdown for DeepSeek; docs say 'actual invocation results prevail'.

- The free-quota page does not list which models currently have quota; it defers to the console Free Tier page, so per-model eligibility (and whether qwen4-max's 1M is still live) must be checked live.

- No page in this set documents a per-request header for workspace or for built-in tool enablement; built-in tools are described elsewhere (Token Plan FAQ points to /token-plan/best-practices/built-in-tools and says they are auto-triggered via the Responses API).

- The 401 mapping is stated in /token-plan/token-plan-faq (outside the assigned sections) and is quoted above; the assigned api-keys page states the non-interchangeability rule but does not itself enumerate 401 strings.

- Audit logs for Token Plan traffic are not documented in these pages; Analytics/Logs are pay-as-you-go only.

- Exact numeric RPM for Token Plan endpoints is not published - 'adjusted dynamically based on overall load', only concurrency guidance by tier is given.

- All six assigned URLs returned full content; no retries or unreachable pages.

- glm-5.2-fast-preview function-calling support is undocumented; must be probed.

- Whether qwen4-max allows parallel_tool_calls together with 4 cache breakpoints is not explicitly stated; assume yes, verify with a 2-turn probe.

- Cache rates for the token-plan.maas.qwencloudapi.com endpoint are not confirmed; docs list Singapore/Beijing-Global list prices only.

- Chat-completion rate limits live in administration/rate-limits, outside assigned scope.

- response_format + tools in one request: undocumented, needs a live probe.

- enable_search / enable_code_interpreter inside Batch or Batch Chat: undocumented.

- Batch output drops reasoning_content, so batch cannot feed a thinking-mode agent loop.

- max_tokens range contradiction (32768 vs 262144).

- deepseek-v4.1-flash-1017 default thinking state ambiguous.

- Beijing batch model list not rendered in fetched HTML.

- Exact 400 'supported AP...' text is not in the public error reference; live reproduction not done (reader's sandbox had a placeholder key → 401; main-thread probes authenticated fine, so reproduction IS possible with the real key). Needs one vision request with the valid sk-sp- key to capture the full 400 message and request_id.

- Whether Responses API accepts built-in tools and function tools in the same request for qwen4-max/deepseek-v4.1-flash-1017 - undocumented; requires an empirical test.

- Whether Token Plan image-search billing maps to the $8/1k Singapore list price or a Credits-per-invocation rate - Token Plan docs only say 'per successful invocation, deducted from Credits'.

- Whether monitoring alerts evaluate Token Plan traffic (Analytics explicitly excludes it) - unconfirmed.

- (main) Root cause of raw-HTTP 401 vs SDK 200 on token-plan host: mechanism unknown (edge/WAF hypothesis unverified). Workaround: SDK only.
- (main) Responses built-ins + CLIENT function tools in one request on qwen4-max/deepseek: docs say exclusive; not re-probed since the helper route avoids it.
- (main) Token Plan numeric Credits-per-invocation rates for built-ins: unpublished; console Model usage view is authoritative.
- (main) Whether monitoring alerts evaluate Token Plan traffic (Analytics explicitly excludes Token Plan).
- (main) vision_analyze 400 root cause in this environment: reader diagnosis (placeholder key) contradicted by main-thread probes; never reproduced — see Part C vision annotation.


## Part F — Complete developer-guides source index (146 pages)


✅ = studied. Batch 1 (2026-12-07 morning): 38 core pages read directly (Part C). Batch 2 (2026-12-07 ~07:51 UTC): remaining 108 pages read by 10 parallel deepseek-v4.1-flash-1017 subagents; per-page digests with source URLs in references/batch2-reader-0.md … batch2-reader-9.md. Coverage verified programmatically: 108/108 assigned URLs present in reader digests, 0 missing. Reader output is self-report, subordinate to Part A live probes; cross-cutting synthesis in Part G.


- ✅ https://docs.qwencloud.com/developer-guides/accuracy-tuning/explicit-cache-best-practice

- ✅ https://docs.qwencloud.com/developer-guides/accuracy-tuning/image-generation

- ✅ https://docs.qwencloud.com/developer-guides/accuracy-tuning/overview

- ✅ https://docs.qwencloud.com/developer-guides/accuracy-tuning/speech-recognition

- ✅ https://docs.qwencloud.com/developer-guides/accuracy-tuning/text-generation

- ✅ https://docs.qwencloud.com/developer-guides/accuracy-tuning/video-generation

- ✅ https://docs.qwencloud.com/developer-guides/administration/api-keys

- ✅ https://docs.qwencloud.com/developer-guides/administration/dynamic-rate-limits

- ✅ https://docs.qwencloud.com/developer-guides/administration/rate-limits

- ✅ https://docs.qwencloud.com/developer-guides/administration/workspace

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/chatbox

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/cherry-studio

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/claude-code

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/cline

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/codex

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/cursor

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/deepseek-harness

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/hermes-agent

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/kilo-cli

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/openclaw

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/opencode

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/other-tools

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/qoder

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/qwen-code

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/qwenpaw

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/trae

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/vscode

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/workbuddy

- ✅ https://docs.qwencloud.com/developer-guides/clients-and-developer-tools/zcode

- ✅ https://docs.qwencloud.com/developer-guides/custom-models/overview

- ✅ https://docs.qwencloud.com/developer-guides/datasets/create-dataset

- ✅ https://docs.qwencloud.com/developer-guides/datasets/manage-datasets

- ✅ https://docs.qwencloud.com/developer-guides/datasets/overview

- ✅ https://docs.qwencloud.com/developer-guides/deployment/manage-deployments

- ✅ https://docs.qwencloud.com/developer-guides/deployment/overview

- ✅ https://docs.qwencloud.com/developer-guides/embeddings/embedding

- ✅ https://docs.qwencloud.com/developer-guides/embeddings/reranking

- ✅ https://docs.qwencloud.com/developer-guides/evaluation/evaluation-dimensions

- ✅ https://docs.qwencloud.com/developer-guides/evaluation/evaluation-tasks

- ✅ https://docs.qwencloud.com/developer-guides/evaluation/overview

- ✅ https://docs.qwencloud.com/developer-guides/fine-tuning/create-fine-tuning-job

- ✅ https://docs.qwencloud.com/developer-guides/fine-tuning/hyperparameters

- ✅ https://docs.qwencloud.com/developer-guides/fine-tuning/manage-fine-tuning-jobs

- ✅ https://docs.qwencloud.com/developer-guides/fine-tuning/overview

- ✅ https://docs.qwencloud.com/developer-guides/fine-tuning/training-billing

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/embedding-models

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/image-models

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/introduction

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/latest-model

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/model-prices

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/model-selection

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/pricing

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/regions

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/text-generation-models

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/video-models

- ✅ https://docs.qwencloud.com/developer-guides/getting-started/world-model/happyoyster-guide

- ✅ https://docs.qwencloud.com/developer-guides/image-generation/image-editing

- ✅ https://docs.qwencloud.com/developer-guides/image-generation/image-erase-completion

- ✅ https://docs.qwencloud.com/developer-guides/image-generation/instance-segmentation

- ✅ https://docs.qwencloud.com/developer-guides/image-generation/text-to-image

- ✅ https://docs.qwencloud.com/developer-guides/image-generation/wan-image-editing

- ✅ https://docs.qwencloud.com/developer-guides/image-generation/wan21-image-editing

- ✅ https://docs.qwencloud.com/developer-guides/integrations/alerts

- ✅ https://docs.qwencloud.com/developer-guides/integrations/mlops-observability

- ✅ https://docs.qwencloud.com/developer-guides/multimodal/ocr

- ✅ https://docs.qwencloud.com/developer-guides/multimodal/vision

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/async-task-management

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/connection-pooling

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/context-cache

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/cost-optimization

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/explicit-cache-qwen4

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/latency-optimization

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/multi-turn

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/prime-mode

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/safety

- ✅ https://docs.qwencloud.com/developer-guides/run-and-scale/streaming

- ✅ https://docs.qwencloud.com/developer-guides/security-compliance/audit-logs

- ✅ https://docs.qwencloud.com/developer-guides/security-compliance/data-security

- ✅ https://docs.qwencloud.com/developer-guides/speech/asr

- ✅ https://docs.qwencloud.com/developer-guides/speech/asr-realtime

- ✅ https://docs.qwencloud.com/developer-guides/speech/audio-generation

- ✅ https://docs.qwencloud.com/developer-guides/speech/best-practices

- ✅ https://docs.qwencloud.com/developer-guides/speech/file-translation

- ✅ https://docs.qwencloud.com/developer-guides/speech/improve-recognition-accuracy

- ✅ https://docs.qwencloud.com/developer-guides/speech/multimodal-speech

- ✅ https://docs.qwencloud.com/developer-guides/speech/omni-models

- ✅ https://docs.qwencloud.com/developer-guides/speech/omni-voice-cloning

- ✅ https://docs.qwencloud.com/developer-guides/speech/omni-voice-list

- ✅ https://docs.qwencloud.com/developer-guides/speech/qwen-audio-live

- ✅ https://docs.qwencloud.com/developer-guides/speech/qwen-audio-realtime

- ✅ https://docs.qwencloud.com/developer-guides/speech/realtime-multimodal-speech

- ✅ https://docs.qwencloud.com/developer-guides/speech/realtime-streaming

- ✅ https://docs.qwencloud.com/developer-guides/speech/realtime-translation

- ✅ https://docs.qwencloud.com/developer-guides/speech/s2s-models

- ✅ https://docs.qwencloud.com/developer-guides/speech/speech-to-text-models

- ✅ https://docs.qwencloud.com/developer-guides/speech/ssml

- ✅ https://docs.qwencloud.com/developer-guides/speech/tts

- ✅ https://docs.qwencloud.com/developer-guides/speech/tts-high-concurrency-best-practices

- ✅ https://docs.qwencloud.com/developer-guides/speech/tts-models

- ✅ https://docs.qwencloud.com/developer-guides/speech/voice-cloning

- ✅ https://docs.qwencloud.com/developer-guides/speech/voice-design

- ✅ https://docs.qwencloud.com/developer-guides/speech/voice-list/cosyvoice

- ✅ https://docs.qwencloud.com/developer-guides/speech/voice-list/qwen-audio-tts

- ✅ https://docs.qwencloud.com/developer-guides/speech/voice-list/qwen-tts

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/batch

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/batch-chat

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/cot-summary

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/deep-research

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/document-understanding

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/intent-detect

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/partial-mode

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/quickstart

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/qwen-mt

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/role-playing

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/structured-output

- ✅ https://docs.qwencloud.com/developer-guides/text-generation/thinking

- ✅ https://docs.qwencloud.com/developer-guides/third-party-models/deepseek

- ✅ https://docs.qwencloud.com/developer-guides/third-party-models/glm

- ✅ https://docs.qwencloud.com/developer-guides/third-party-models/glm-zhipu

- ✅ https://docs.qwencloud.com/developer-guides/third-party-models/kimi

- ✅ https://docs.qwencloud.com/developer-guides/third-party-models/minimax

- ✅ https://docs.qwencloud.com/developer-guides/third-party-models/vidu

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/code-interpreter

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/function-calling

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/image-search

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/mcp

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/pdf-understanding

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/web-scraping

- ✅ https://docs.qwencloud.com/developer-guides/tool-calling/web-search

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-asr-streaming

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-audio-realtime

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-fun-asr-realtime

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-livetranslate

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-omni-ptt

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-omni-realtime

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/aoq-tts-realtime

- ✅ https://docs.qwencloud.com/developer-guides/tutorials/realtime/webrtc-omni-realtime

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/digital-human

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/image-to-video

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/image-to-video-first-last

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/reference-video

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/style-transform

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/text-to-video

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/video-editing

- ✅ https://docs.qwencloud.com/developer-guides/video-generation/videoretalk

- ✅ (partial — extractor 50k-char cap cut the params/limits section; see G10) https://docs.qwencloud.com/developer-guides/video-generation/wan30-video


Studied: 146/146 fetched — batch 1: 38 direct + live probes; batch 2: 108 via readers (145 fully digested; wan30-video partial, see G10).


### Supplementary / child pages also read
- https://docs.qwencloud.com/resources/free-quota
- https://docs.qwencloud.com/api-reference/chat/openai-chat
- https://docs.qwencloud.com/api-reference/chat/openai-responses
- https://docs.qwencloud.com/api-reference/preparation/error-messages
- https://docs.qwencloud.com/token-plan/overview.md
- https://docs.qwencloud.com/token-plan/personal/token-plan-personal-overview.md
- https://docs.qwencloud.com/token-plan/token-plan-permissions-and-usage.md
- https://docs.qwencloud.com/token-plan/token-plan-faq.md
- https://docs.qwencloud.com/token-plan/best-practices/built-in-tools.md
- https://docs.qwencloud.com/token-plan/best-practices/add-vision-skill.md
- https://docs.qwencloud.com/llms.txt
## Part G — Batch-2 cross-cutting findings (108 pages, 2026-12-07)

Full per-page digests: `batch2-reader-0.md` … `batch2-reader-9.md` in this directory (each page entry carries its source URL). Findings below are the harness-relevant synthesis; reader claims are self-reports, subordinate to Part A live probes.

### G1. Token Plan usage-scope warning (highest-stakes finding)
The clients-and-developer-tools/other-tools page states Token Plan (Individual and Team) keys are permitted ONLY for "AI programming tools and OpenClaw-type agents"; workflow platforms (Dify/n8n/Coze), API-testing tools (Postman/Insomnia) and "custom applications (automated scripts, application backends calling the API directly)" are explicitly NOT supported, with possible subscription suspension or key ban. Mitigating evidence: accuracy-tuning/explicit-cache-best-practice lists **Hermes as a native Anthropic-protocol client** alongside Claude Code/OpenCode/OpenClaw. Net: the two pages conflict — naming Hermes in a best-practices list is weaker evidence than the explicit ban, which does not enumerate Hermes. Treat scheduled/backend/automation use as PROHIBITED PENDING CLARIFICATION on both Individual and Team (SKILL fact 12); escalate to Chris before any cron/scheduled QwenCloud call. Flagged, not resolved. Sources: batch2-reader-1.md (other-tools), batch2-reader-9.md (explicit-cache).

### G2. Wires and endpoints
- OpenAI-compatible: `https://token-plan.maas.qwencloudapi.com/compatible-mode/v1` (Token Plan) / `https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1` (PAYG). Anthropic-compatible: same hosts + `/apps/anthropic`. Keys are per-plan AND per-region; mixing → 401 (every client FAQ agrees).
- Codex page config uses `wire_api = "responses"` on the Token Plan compatible-mode base URL → Responses API on Token Plan is documented, consistent with live probes A1–A5 (Responses built-ins on qwen4-max).
- No GET /models reported on either wire — client-guide evidence only (CC Switch probes 404; DeepSeek Harness page states it explicitly); not confirmed in the API reference → hardcode model catalogs.
- WorkBuddy supports Chat Completions only (client-scoped limitation, not endpoint-scoped).
Sources: batch2-reader-0.md, batch2-reader-1.md.

### G3. deepseek-v4.1-flash-1017 (our delegation/review model)
1M context; thinking ON by default for the listed V4 models (the page names `deepseek-v4.1-flash`, not `-1017` explicitly — treat as the alias default); `reasoning_effort` ∈ {low, high, max}, default **high** (`low` listed for v4.1-flash/v4-flash-0731/v4-pro-0813; alias mapping minimal→low, medium/xhigh→high, ultra→max — verify `low` on `-1017`); `thinking_budget` NOT supported; `max_tokens` default 393,216; temperature default 1.0; implicit cache only (explicit cache_id calls fail); no batch, no fine-tuning; native image input; function calling OK; Responses API in all 6 regions with web_search/web_extractor/code_interpreter (documented; built-in tool behavior on deepseek UNTESTED by our probes — A1–A5 are qwen4-max). The review-call empty-output incident was a too-small completion cap under default effort=high (empty at 16k and 40k); fixes: raise the cap to fit thinking+answer, or `enable_thinking: false` via extra_body (changes behavior materially). Source: batch2-reader-7.md (third-party-models/deepseek).

### G4. Explicit cache = primary cost lever (Hermes named as native client)
`cache_control: {"type":"ephemeral"}` on array-form content blocks; min 1024 tokens; max 4 markers; TTL 5 min renewed on hit; creation +25%, hits at 10% of input price (one hit breaks even); explicit and implicit cache mutually exclusive per request; Qwen3.5+ = message-level breakpoints only (multiple system messages merge); pre-Qwen3.5 supports content-level (intra-message) breakpoints; tool definitions are part of the cached prefix — any tool-order/field-order change breaks hits; ordering: system persona → tools → project context → conversation. Verify via `usage.prompt_tokens_details.cached_tokens` (OpenAI) / `cache_read_input_tokens` (Anthropic). Source: batch2-reader-9.md.

### G5. qwen4-max output/recovery mechanics
1M context; max output 131,072 non-thinking, 262,144 thinking+answer combined; defaults reasoning_effort=high, thinking_budget=131072. Partial mode (`partial: true` on trailing assistant message) supported on qwen4-max **in non-thinking mode only** (thinking mode does NOT support prefix continuation) → recover `finish_reason=length` by re-sending truncated text as prefix; response contains ONLY the continuation. Client-side caps are a recurring trap: Claude Code needs CLAUDE_CODE_MAX_OUTPUT_TOKENS=131072; OpenCode/Kilo default 32000; Qwen Code 32768. Codex catalog declares supports_parallel_tool_calls=false for all models. Sources: batch2-reader-0.md, batch2-reader-1.md, batch2-reader-6.md.

### G6. Third-party model quirks
glm-5.3: thinking-only — enable_thinking=false is silently IGNORED; tool_stream defaults TRUE (incremental tool-call args — single-chunk parsers break); max_tokens must be int (boolean true is read as 1 → truncated output). ZHIPU/GLM-5.3 (marketplace-activated, distinct offering): reasoning_effort default **max**; passing thinking disabled FAILS the request (hard error, not a no-op); no web search on any GLM/ZHIPU model. Chain-of-thought bills as output tokens on all third-party pages. Rate limits published only for MiniMax (500 RPM / 1M TPM) and Vidu (300 RPM). Source: batch2-reader-7.md.

### G7. Specialized models — mostly Beijing-only, NOT reachable with our SG Token Plan key
qwen-deep-research (DashScope-native only, stream=True required, $7.742/$23.367 per 1M, 1M ctx); qwen-doc-turbo (253k via doc_url/file_id vs 9k inline cap, $0.087/$0.144); tongyi-intent-detect-v3 (8k ctx, ≤10 tools, custom tags/tool_call envelope, $0.058/$0.144); image-erase-completion + image-instance-segmentation (Beijing, free-trial-only). All need a Beijing-region key on cn-beijing.maas.qwencloudapi.com (batch2-reader-6.md). Also Beijing-only/region-gated per readers 5–7: qwen3.5-ocr, qwen3-vl-embedding, multimodal-embedding-v1, MiniMax-M2.5, kimi-k2.6, video-style-transform, videoretalk, wan2.2-s2v, voice-design, wanx2.1-imageedit (wan2.1 IDs flip to wanx2.1-* in Beijing). Sources: batch2-reader-5.md, batch2-reader-6.md, batch2-reader-7.md.

### G8. Speech / video / image: regional hosts, Token Plan eligibility mostly unstated
- Most speech/video/image guide pages show regional maas hosts (ap-southeast-1, cn-beijing); BUT the Token Plan integration-overview page (read by reader 3 as supporting evidence) documents speech ON token-plan.*: TTS `https://token-plan.maas.qwencloudapi.com/api/v1/services/audio/tts/SpeechSynthesizer`, ASR `…/api/v1/services/aigc/multimodal-generation/generation`, realtime voice `wss://token-plan.maas.qwencloudapi.com/api-ws/v1/realtime?model=qwen-audio-3.0-realtime-plus`. Per-model Credits eligibility is explicitly stated only for realtime-multimodal-speech (all three protocols, subject to plan model lists) and wan3.0-video; the rest UNSTATED — do not assume Credits cover them.
- Async media pattern: POST with `X-DashScope-Async: enable` → poll `/api/v1/tasks/{task_id}` → result URLs expire in 24h.
- Concrete ops numbers: ASR status queries 20 QPS (raisable to 100), upload-credential API 100 QPS, SDK async default 32; TTS WebSocket closes after 60s idle; videoretalk 1 req/s, concurrency 1; audio input 16kHz mono PCM in / 24kHz out; live-translate bills 7 tokens/s in, 12.5 tokens/s out.
- TTS realtime callback rules (reader 9, AOQ): only PCM+Segment mode delivers audio — Stream/Opus are SILENT with no error code; enqueue only on the SDK thread (SDK calls/main-thread waits → deadlock); one callback ≠ one packet, trailing partial frame may never arrive; server drops after ~60s idle.
- Qwen-Image editing is reachable via OpenAI-compatible `/compatible-mode/v1/images/generations` with an `image` field (no multipart /images/edits, no mask) (batch2-reader-5.md).
Sources: batch2-reader-2.md, batch2-reader-3.md, batch2-reader-4.md, batch2-reader-5.md.

### G9. Fine-tuning / platform: not our path
Only Qwen3.6-Flash is fine-tunable (SFT + LoRA only); qwen4-max and deepseek-v4.1-flash-1017 are NOT. Console-only workflow (no documented REST API); Singapore/Beijing regions only; hyperparameter max_length=32768 silently DISCARDS longer samples; checkpoint → publish → custom model → deploy handoff with undisclosed checkpoint TTL (batch2-reader-8.md). Sources: batch2-reader-8.md.

### G10. Batch-2 gaps (honest limits)
- Per-unit pricing absent on most pages (defers to qwencloud.com/models catalog); Token Plan Credits rates for built-in tools remain console-authoritative.
- Token Plan eligibility for most modalities and specialized models unstated.
- Numeric RPM/TPM absent except the few cases in G6/G8.
- Reader 4's wan30-video page hit the extractor's 50k-char cap mid-table; its parameter/limits section unrecorded.
- Reader 8's output began with a leaked reasoning fragment before the JSON; JSON parsed cleanly after it (coverage check passed).
