# SPX ultra-short-horizon two-method cross-check

Use this reference when the user asks for SPX ultra-short-horizon trading research, especially with the trigger phrases:

- `download ai analysis pack` — the **first method**, pack-forward analysis.
- `llm ultra short spx analysis`, `second reverse way analysis`, or `reverse way analysis` — the **second method**, reverse LLM analysis.
- `two-way SPX analysis` or `two direction analysis` — run both methods and cross-check them.

This is an orchestration pattern for trading research. Detailed options-trading mechanics remain in the owner's Theta-dashboard repository; this file defines how the research agent sequences evidence and compares the two answers.

## Method 1 — pack-forward analysis

Trigger: the user asks to **download AI analysis pack**, use the pack, or run the normal SPX 30-minute pack read.

1. Download the live AI Analysis Pack from the Theta-dashboard production endpoint.
2. Analyze the pack's option data directly; do not merely repeat its canned narrative.
3. At the same time, gather web/MCP evidence: AlphaAI for the scored event wire and calendar, Parallel for broad narrative and an independent typed direction call, plus host-native search for fresh public quotes or targeted verification.
4. Synthesize the pack-first answer with explicit Bearish / Sideways / Bullish probabilities, confidence, invalidation, and risk discipline.

## Method 2 — reverse LLM ultra-short SPX analysis

Trigger: the user asks for **llm ultra short spx analysis**, **second reverse way analysis**, **reverse way analysis**, or a pure LLM/web research read apart from the pack.

1. Start from public web/MCP evidence only. Do **not** download the AI Analysis Pack and do **not** use its canned analysis.
2. Fire concurrent retrieval because ultra-short latency matters:
   - Parallel `web_decisions` for the independent next-30-minute direction vote;
   - Parallel `web_research` or `web_search` for the daily macro/news narrative;
   - AlphaAI calendar, macro, actionable news, and index/ETF ticker searches when available;
   - host-native search or public quote endpoints for fresh index reaction and scheduled-data prints.
3. Use daily-scope news for context, but make the trading decision for the next 30 minutes. For ultra-short horizons, immediate public market reaction to a fresh print is often stronger evidence than the headline itself.
4. Commit to an initial direction with Bearish / Sideways / Bullish probabilities, confidence, invalidation, and a risk-discipline reminder. Never use symmetric both-sides language as insurance.
5. After the independent web/LLM read exists, cross-check it against live Theta board endpoints directly — not through the pack ZIP. Useful endpoints include `board-health`, `market_exposure`, `session_fep`, `trap_warning`, `trend_strength`, `volatility_meter`, `price_momentum`, `metric_strip`, `cross_exec`, `raw_mechanics`, `dex_vex`, `session_flow`, and `strategy_engine`.
6. State clearly whether the board confirms, contradicts, or only partially validates the web-first call. Preserve the distinction between the initial independent read and the refined endpoint-cross-checked read.

## Two-way cross-check output

When the user asks for both methods or a two-way cross-check, report in this order:

1. **Method 1 pack-forward read** — probabilities, path, confidence, invalidation.
2. **Method 2 reverse LLM read** — probabilities, path, confidence, invalidation.
3. **Agreement / conflict matrix** — direction, magnitude, timing, flow quality, volatility, and key levels.
4. **Final blended call** — committed probabilities summing to 100, the reason the blend moved toward one method, and one invalidation print.
5. **Risk discipline** — position sizing and overtrading warning.

Do not treat agreement as proof. Agreement raises confidence only when the inputs are meaningfully independent: pack/backend option data in Method 1 versus public web/MCP evidence first in Method 2. If Method 2 uses board endpoints before forming its initial answer, it is no longer reverse-independent; say so.
