# Context, prompt caching, and what a turn really costs

The chat-completions API is stateless: every turn re-sends the system prompt, memory, the whole thread and every tool result. That is the protocol, not a Hermes inefficiency — any agent doing tool loops does the same.

## Why full history, not a summary

The tool loop needs the model to see its own prior calls and their results; a summary loses exactly the numbers, quotes and error strings a decision turns on. History is only ever compressed by compaction, never split per task.

## Compaction settings on this host (verified 2026-12-06)

- `compression.threshold: 0.5`, but the <512K floor raises the effective trigger: on the 131,072-window qwen route it fires at 85% = 111,411 tokens.
- `target_ratio: 0.2`, `protect_last_n: 20`, `protect_first_n: 3`, `max_attempts: 6`.
- `hygiene_max_turn_hold_seconds: 25`, `idle_compact_after_seconds: 900`, `proactive_prune_tokens: 90000` (`min_result_chars` 8000, `min_reclaim` 4096).
- Summarizer aux = `deepseek-v4.1-flash` on the qwen-compatible endpoint; a full summary of a ~130K thread takes ~60s.
- The summary is itself re-sent on every later turn.

## Repeated compression warnings = contention, not failure
Symptom: every turn logs `exceeded the turn-hold budget ... proceeding without compression this turn` plus 2–4× `compression skipped: another path is compressing`, and sometimes `still ~N tokens after compression`. The gateway hygiene worker and the agent's own compression path race; the hold expires before the ~60s summary lands, so the turn runs uncompressed and re-triggers next turn. Remedy: idle compaction (off the turn path) + proactive prune (shrink before the LLM trigger) + a longer turn hold + more attempts. Verify a successful cycle in `gateway.log`: `compressed N → M msgs, ~X → ~Y tokens`.

## Prefix caching is the real lever

An unchanged prefix bills at the cache-read rate. Measured main session, 2026-12-04: 80 calls, 6,729,633 input tokens, **97.57% cache reads**, only 2,047 fresh tokens per call, $0.0714 total (≈HK$0.56). At full price the same traffic would have cost roughly 41× the fresh-token share.

Cache prices: DeepSeek $0.001–0.006/M read; Qwen $0.0712/M read and $1.7813/M write. On an agent loop the cache-read gap matters more than the list price.

## Where the money actually goes

1. **Session length** — call n carries everything before it; cost grows roughly quadratically in turns.
2. **Cache invalidation** — editing earlier messages (a scrub, a rewrite) makes the next call a full-price read.
3. **Large tool results** — one 8k-character page rides in every later turn.

## Operating rules

- Before starting an important or long operation (multi-file redesign, deploy, big review, anything with many tool calls), check context headroom first: read the newest `Session hygiene: N messages, ~X tokens` line in `~/.hermes/logs/gateway.log` and compare X to the trigger. If it is within ~15% of the trigger, ask Chris to send `/compress` (or `/compress here N` to keep N turns) and wait for it before starting — mid-operation compression warnings interrupt the work and the user experiences them as repeated noise. There is NO agent-side compression tool; `/compress` is user-issued, so never claim to have compressed the thread yourself.
- New topic → `/new`. Mechanical work (config, deploy, routing) → fresh session or a delegated child; children never receive the chat history, which is the cheapest isolation available.
- Ten long sessions of ten turns beat one hundred-turn session.
- `proactive_prune_tokens` ~6000 with `min_result_chars` 8000 drops stale big results automatically; set it only when losing old evidence is acceptable.
- Keep unused MCP servers off — tool schemas ride every call too.
- `reasoning_content` is sent back to the provider on later turns, so a phrase in the model's own thinking persists just like a user message (see `hermes-model-routing/references/input-inspection-hygiene.md`).
