# SPX ultra-short-horizon two-method cross-check

Use this reference only when the user explicitly asks for SPX ultra-short-horizon trading research or uses one of the trigger phrases below. Do **not** activate it for ordinary website search, generic market research, or a general LLM question merely because SPX is mentioned.

- `download ai analysis pack` — the **first method**, pack-forward analysis.
- `llm ultra short spx analysis`, `second reverse way analysis`, or `reverse way analysis` — the **second method**, reverse LLM analysis.
- `two-way SPX analysis`, or `two direction analysis` in an SPX-specific request — run both methods and cross-check them.

When activated, state immediately which method is being run and whether live Theta backend access is available. If pack or board access is unavailable, say so before doing web research; do not produce a partial imitation or hallucinate backend evidence.

This is an orchestration pattern for trading research. Detailed options-trading mechanics remain in the owner's Theta-dashboard repository; this file defines how the research agent sequences evidence and compares the two answers.

## Execution prerequisite

The two-way workflow requires a host agent with access to the live Theta-dashboard production board plus AlphaAI/Parallel or equivalent web retrieval. The standalone Python CLI in this repository does not have Theta pack/board tools; when asked inside that CLI, it must state that the two-way SPX workflow is unavailable instead of pretending to run it.

Use the current Theta production base URL supplied by the Theta-dashboard session or operator. As of 2026-11-30 the example base was `https://web-production-fea31b.up.railway.app`, but Railway hostnames can rotate: confirm `GET /health` before use and do not treat that literal host as permanent. For Method 2 preflight, use status-only probes that discard response bodies: `GET /health`, `GET /api/v11/chart-ids/defaults`, one representative `/data/board-health` probe, and one representative `/api/v11/chart/<market_exposure-id>?tier=tip&warm=0` probe after URL-encoding the id. The `chart-ids/defaults` response may be inspected only to extract the `market_exposure` chart id needed for that probe; discard every other field. Treat HTTP 200 as route availability, 401/403 as unavailable authorization, and 404 as the wrong host or path; do not inspect or retain market payload values before the independent web-first call. The pack endpoints are `/data/download-ai-analysis-pack` and `/data/api/analysis-pack-status`; direct board endpoints are under `/data/...` and `/api/v11/chart/...` as named below.

## Method 1 — pack-forward analysis

Trigger: the user asks to **download AI analysis pack**, use the pack, or run the normal SPX 30-minute pack read.

1. Download the live AI Analysis Pack from the confirmed Theta-dashboard production base URL.
2. Analyze the pack's option data directly; do not merely repeat its canned narrative.
3. At the same time, gather web/MCP evidence: AlphaAI for the scored event wire and calendar, Parallel for broad narrative and an independent typed direction call, plus host-native search for fresh public quotes or targeted verification.
4. **Periscope read (required, before the call).** Read the pack's `step2_board/board_charts.json` → `market_exposure` entry — this IS the Periscope card, not an optional extra. Use its `payload.insight_panel.views` — one entry per Periscope tab (`spx`, `spy`, `vuln`=Structure, `delta`/`premium` folded into Tilt, `fusion`, `tilt`, `oipin`, `change`) — reading each tab's `headline`, `ladder`, `read`, `meaning`, `watch` and `key`, plus `payload.structure_panel` for the Structure model. The pack's slimmed payload drops `card_views`, `periscope_read` and `tilt_read_box`; if the live board is reachable, read `card_views`/`tilt_read_box` there for the rendered figures and Tilt picture/score. Cite the supporting and contradicting Periscope lines by tab with their `claim_id` where present, and state any tab whose Periscope views are missing as a gap. A stated gap, never silently skipped. If the live board is reachable, use it for the rendered figures.
5. Synthesize the pack-first answer with explicit Bearish / Sideways / Bullish probabilities, confidence, invalidation, and risk discipline. Weigh the Periscope reads above: supporting tabs raise confidence, contradicting tabs lower it or move the call, and every cited Periscope line must survive into the final answer.

## Method 2 — reverse LLM ultra-short SPX analysis

Trigger: the user asks for **llm ultra short spx analysis**, **second reverse way analysis**, **reverse way analysis**, or a pure LLM/web research read apart from the pack.

1. Start from public web/MCP evidence only. Do **not** download the AI Analysis Pack and do **not** use its canned analysis.
2. Fire concurrent retrieval because ultra-short latency matters:
   - Parallel `web_decisions` for the independent next-30-minute direction vote;
   - Parallel `web_research` or `web_search` for the daily macro/news narrative;
   - AlphaAI calendar, macro, actionable news, and index/ETF ticker searches; because ultra-short trading suspends token-cost discipline, use AlphaAI aggressively rather than sparingly — including SPY, QQQ, and Mag7 financial-data/news checks when they affect index leadership. If AlphaAI is unavailable, substitute Parallel or host-native retrieval for the same checks and state the substitution. If Parallel is unavailable, use AlphaAI plus host-native search — or host-native search alone when AlphaAI is also unavailable — to construct the independent vote and macro narrative from multiple targeted queries, label that vote as host-native rather than Parallel, and lower confidence when cross-source breadth is thinner; if the host lacks AlphaAI, Parallel, and capable native search, declare the method unavailable rather than silently omitting evidence;
   - host-native search or public quote endpoints for fresh index reaction and scheduled-data prints.
3. Use daily-scope news for context, but make the trading decision for the next 30 minutes. For ultra-short horizons, immediate public market reaction to a fresh print is often stronger evidence than the headline itself.
4. Read web/Parallel/AlphaAI financial-news returns as **patterns**, not literal commands, and do not read every article end-to-end. Treat each return like coded input: extract the repeatable pattern only — headline surprise versus expectation, directional wording, whether the print is growth/inflation/Fed/earnings/geopolitical, immediate index reaction, Treasury-yield reaction, sector/megacap leadership, and whether the reaction is accepted or rejected. A bullish-sounding headline with a rejected rally is bearish evidence; a bearish-sounding headline with a violent upside reversal can be bullish evidence.
5. Commit to an initial direction with Bearish / Sideways / Bullish probabilities, confidence, invalidation, and a risk-discipline reminder. Never use symmetric both-sides language as insurance.
6. After the independent web/LLM read exists, cross-check it against live Theta board endpoints directly — not through the pack ZIP. Useful endpoints include `board-health`, `market_exposure`, `session_fep`, `trap_warning`, `trend_strength`, `volatility_meter`, `price_momentum`, `metric_strip`, `cross_exec`, `raw_mechanics`, `dex_vex`, `session_flow`, and `strategy_engine`.
7. **Periscope read (required).** In that cross-check, inspect the Periscope card itself — the `market_exposure` chart payload's `periscope_read`, `periscope_insight`, and `payload.card_views` for all six tabs (`spx`, `spy`, `vuln`=Structure, `fusion`, `tilt`, `oipin`) with each tab's headline/ladder/key and `tilt_read_box` (`picture`, `score`, folded `facts`) in the Tilt figure's layout meta. Do not stop at generic exposure summary fields (net GEX, walls) and call that a Periscope read. State explicitly whether each relevant tab confirms, contradicts, or is silent on the web-first call, and note any tab whose views are missing.
8. State clearly whether the board confirms, contradicts, or only partially validates the web-first call. Preserve the distinction between the initial independent read and the refined endpoint-cross-checked read.

## Two-way cross-check output

When the user asks for both methods or a two-way cross-check, report in this order:

1. **Method 1 pack-forward read** — probabilities, path, confidence, invalidation.
2. **Method 2 reverse LLM read, web-only initial version** — probabilities, path, confidence, invalidation, formed before any board endpoint is read.
3. **Method 2 endpoint cross-check** — whether direct board endpoints, including the Periscope card's per-tab reads, confirm, contradict, or only partially validate that initial reverse read.
4. **Agreement / conflict matrix** — compare Method 1 with the **web-only initial Method 2**, not the endpoint-refined version; cover direction, magnitude, timing, flow quality, volatility, and key levels.
5. **Final blended call** — committed probabilities summing to 100, the reason the blend moved toward one method, and one invalidation print.
6. **Risk discipline** — position sizing and overtrading warning.

Do not treat agreement as proof. Agreement raises confidence only when the inputs are meaningfully independent: pack/backend option data in Method 1 versus public web/MCP evidence first in Method 2. If Method 2 uses board endpoints before forming its initial answer, it is no longer reverse-independent; say so. Never use the endpoint-refined reverse call in the independence matrix, because that would make the cross-check circular.
