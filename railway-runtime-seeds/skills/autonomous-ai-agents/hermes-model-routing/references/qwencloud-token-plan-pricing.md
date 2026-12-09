# QwenCloud Token Plan pricing + model comparison (verified 2026-12-03)

Endpoint `token-plan.maas.qwencloudapi.com` = **Token Plan subscription** (Credits billing, Singapore region / Global inference scope). Distinct from the pay-as-you-go `ap-southeast-1.maas.qwencloudapi.com` endpoint in qwencloud-builtin-web-search.md. USD list rates below are the public proxy for relative credit cost; actual Credits per call depend on model, tokens, thinking mode and tool calls — check console **Model usage**.

## List prices (international PAYG, USD per 1M tokens, in/out)

| model | input | output | night discount |
|---|---|---|---|
| qwen4-max | 1.50 | 4.50 | NONE |
| qwen3.8-max | 2.00 | 6.00 | 60% off (pay 40%) |
| qwen3.8-flash | 0.15 | 0.47 | 60% off (pay 40%) |
| deepseek-v4.1-flash / -1017 | 0.30 busy / 0.15 idle | 1.20 busy / 0.60 idle | 50% off credits |

- **Night window: 22:00–08:00 UTC+8** = 14:00–00:00 UTC = **09:00–19:00 ET** → covers the whole US trading session. Official EN docs say "60% off"; official CN docs say 4折 (= pay 40%) — consistent, NOT a mistranslation. DeepSeek 5折 = 50% off. qwen4-max is excluded from night discounts.
- Night effective: qwen3.8-max ≈ $0.80/$2.40; qwen3.8-flash ≈ $0.06/$0.188. DeepSeek already has idle/busy PAYG rates; whether the Token Plan 50% stacks on idle or busy is not stated — don't overclaim.
- **qwen3.8-max is OLDER and PRICIER than qwen4-max at list** ($2/$6 vs $1.5/$4.5). It only undercut qwen4-max during the night window. Never swap main to 3.8-max for cost alone.
- **WHY 3.8-max > 4-max (official, verified 2026-12-07):** deliberate generational price cut — qwen4-max listed 25% below the previous flagship AND more token-efficient. Alibaba launch blog (alibabacloud.com/blog/qwen4-max-one-flagship-for-complex-work-at-a-price-that-scales_603806): Work360 avg cost/task $1.67 vs $4.43 (−62%); token use −24%/−35% (Work360), −48%/−49% (Terminal-Bench 4.0, 289K→151K); cache-read $0.075 vs $0.25 (−70%); Terminal-Bench 48.5 vs 38.9, Vals 63.2% vs 59.1%. So 3.8-max is pricier AND weaker AND uses more tokens. Night-discount inversion: 3.8-max 60% off at night, 4-max NONE → 3.8-max cheaper ONLY 22:00–08:00 UTC+8. qwen3.8-max is a 2.4T-param MoE; qwen4-max next-gen, more efficient.
- Context: all four 1M. Max output: qwen 128K (256K thinking); **deepseek-v4.1-flash 384K output/reasoning** — biggest, good for long reports. v4.1-flash has visual understanding; TPM: qwen4-max 5M, 3.8-flash 2.5M, 3.8-max 2M, deepseek 1.2M.
- deepseek-v4.1-flash = rolling alias (1M free quota on PAYG); -1017 = pinned Oct-17 snapshot (no free quota). Same price; probe perf near-identical.

## Live probe (same trivial arithmetic prompt, all answered correctly $186)

| model | latency | completion tok | reasoning tok |
|---|---|---|---|
| deepseek-v4.1-flash | 1.7s | 150 | 100 |
| deepseek-v4.1-flash-1017 | 1.8s | 177 | 144 |
| qwen4-max | 3.3s | 194 | 121 |
| qwen3.8-flash | 4.3s | 357 | 318 |
| qwen3.8-max | 5.0s | 214 | 179 |

One easy prompt measures speed/token-efficiency only, NOT reasoning depth. Reasoning tokens bill as output. Per 1k such tasks (output cost): day/busy — 3.8-flash $0.168, deepseek $0.180, 4-max $0.873, 3.8-max $1.284; night — 3.8-flash $0.067, deepseek $0.090, 3.8-max $0.514, 4-max $0.873. qwen3.8-flash has the cheapest sticker; deepseek is fastest and thinks least. At deepseek IDLE rate ($0.6) it beats flash per task ($0.09 vs $0.168).

## Recommendation logic

- **Main: keep qwen4-max** — newest flagship, cheapest max-tier at list, no discount needed.
- **Workhorse (aux/delegation/cron): deepseek-v4.1-flash** — fastest, most token-efficient, 384K output, vision, 50% night credits. Consolidates aux onto the existing Token Plan instead of a separate DeepSeek PAYG bill.
- **Ultra-cheap fan-out: qwen3.8-flash** — lowest sticker, 60% night, built-in web_search/web_extractor/code_interpreter on Responses API; but burns ~2-3x reasoning tokens vs deepseek on the same task.
- **Skip qwen3.8-max as a main substitute**; only worth it for discounted near-flagship night delegation.

## Token Plan ToS constraint (official docs)

Individual plan usage is limited to **interactive use within programming/agent tools** (Claude Code, Cursor, Qwen Code, OpenClaw, etc.); "must not be used for automation scripts, custom application backends, or any non-interactive batch call scenarios." Violation → suspension/key ban. Hermes agent calls via Telegram/Skills are interactive-tool use; pure cron/backend automation is a gray area — keep this in mind before wiring unattended batch jobs to the Token Plan key.

`auto` does not support `tool_choice`, `thinking.budget_tokens` (Anthropic) or `thinking_budget` (OpenAI). See token-plan-auto-mode.md for router behavior.

## Usage tracking

The compatible-mode API has **no cumulative usage endpoint** — probed `/usage`, `/dashboard/billing/usage`, `/dashboard/billing/subscription`, `/credits`, `/user/usage`, `/organization/usage`, `/billing/usage`, `/token_usage`, `/analytics/usage` → all 404. Each response carries per-call `usage` only. Authoritative Token Plan credits/quota: console `home.qwencloud.com/analytics/token-plan/individual` → Model usage (login session, not API key).

Local ledger: Hermes `~/.hermes/state.db` tables `session_model_usage` (per session×model×task: input/output/cache_read/cache_write/reasoning tokens, api_call_count, estimated_cost_usd) and `sessions` (per-session totals; its `model` column can be stale — trust session_model_usage for attribution). Read-only: `sqlite3.connect('file:...?mode=ro', uri=True)`. Counts only Hermes-routed calls since install; raw API probes and other tools sharing the key are excluded. `cache_read_tokens` can dwarf input tokens (113M vs 5.5M observed) — billed at cache rates, keep separate from fresh input.

Sources: docs.qwencloud.com/token-plan/personal/token-plan-personal-overview; docs.qwencloud.com/developer-guides/getting-started/model-prices; platform.qianwenai.com CN overview (4折/5折 wording); www.qwencloud.com/models/{qwen4-max,qwen3.8-max,qwen3.8-flash,deepseek-v4.1-flash}.
