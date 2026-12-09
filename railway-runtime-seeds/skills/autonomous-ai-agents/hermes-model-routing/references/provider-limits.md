# Provider rate and concurrency limits (verified 2026-12-04)

Two different regimes. Never quote one provider's number as the other's.

## DeepSeek native API — concurrency, not RPM

- `deepseek-flash`: **2,500 concurrent requests** per account; `deepseek-v4-pro`: **500**.
- A request holds a slot from send until the response completes; over the cap → HTTP 429.
- Account-level across all keys. Raising it is a free capacity-expansion request.
- `user_id` gives per-user content-safety, KV-cache and scheduling isolation; accounts with raised quotas also get a per-`user_id` cap equal to the model numbers.
- Keep-alive: non-streaming returns blank lines, streaming returns `: keep-alive` comments; the server closes a connection whose inference has not started within 10 minutes.
- Source: https://api-docs.deepseek.com/quick_start/rate_limit

## Alibaba Model Studio / QwenCloud — RPM and TPM, no concurrency figure

- Limits are account-wide, aggregating RAM users, workspaces and API keys.
- `qwen4-max` in Singapore/Beijing: **dynamic (soft) TPM** — 5M / 10M / 20M tokens per minute by monthly spend tier. Level 1 (≤$8,000/mo) guarantees 5M TPM and may burst above it.
- Other regions: fixed **30,000 RPM + 5M TPM**.
- Excess → HTTP 429; usually recovers within a minute.
- Per-model TPM for the other routes sits in `qwencloud-token-plan-pricing.md` (3.8-flash 2.5M, 3.8-max 2M, deepseek-v4.1-flash on Model Studio 1.2M).

## Hermes side

- `delegation.max_concurrent_children = 10` on this host; each child calls its model serially.
- Measured main-session average: ~84k input tokens per API call (97.6% cache reads — they still count toward TPM).

## What that means

- DeepSeek: ten parallel children use ~0.4% of the 2,500 slots. Concurrency is never the constraint.
- Qwen: 5M TPM ÷ 84k ≈ **59 calls/min** before throttling. Ten children on 5–12s calls land near 50–120 calls/min, so the TPM ceiling binds before any slot count would.
- Rule: fan out on DeepSeek; keep Qwen4-Max for single-shot or low-parallelism work.
- Token Plan quota itself is not publicly documented — the Model Studio tiers above are indicative, not a guarantee.

Hermes-side cap diagnosis (why a batch ran fewer children than asked): `hermes-agent/references/delegate-task-concurrency-diagnosis.md`.
