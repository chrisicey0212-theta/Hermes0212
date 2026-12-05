---
name: theta-spx-data-analyst
description: "Use Theta pack data for committed SPX analysis."
version: "1.0"
author: "Chris chrisicey0212-theta"
license: "Private"
platforms: [linux]
metadata:
  version: "1.0"
  repository: "chrisicey0212-theta/Hermes-agent"
  hermes:
    tags: ["theta", "spx", "data-analysis", "trading", "read-only"]
    category: "finance"
    related_skills: []
---

# Theta SPX Data Analyst Skill

Run Chris's ultra-short-horizon SPX analysis from the Theta Dashboard's read-only Hermes API. This is a data-analysis workflow, not a coding task and not a generic market essay. It does not control the board, start pack builds, or use outside market-data feeds. The target is live-session analysis from already-built live board/pack artifacts; DuckDB is only an off-session/history/debug convenience, never a substitute for live-session evidence.

## When to Use

Use when the user asks for an SPX next-30-minute read, AI Analysis Pack analysis, Method 1, reverse/Method 2 analysis, two-way analysis, Theta board chart analysis, or for Hermes to act as the board data analyst.

## Prerequisites

- The Railway image must include the `data` Python extra. Verify once with `execute_code`: `pandas`, `polars`, `pyarrow`, `duckdb`, `matplotlib`, `seaborn`, `kaleido`, and `plotly` import cleanly. Do not install packages mid-session; missing imports mean the deployment image is stale.
- `THETA_BOARD_INTERNAL_URL` and `THETA_HERMES_READONLY_KEY` must exist. `execute_code` intentionally strips secret-looking variables, so authenticated downloads belong in `terminal`; analysis of the downloaded files belongs in `execute_code`.
- Use GET only. Never print, paste, commit, or send the key value. Use shell expansion only.
- Use America/New_York (ET) for every time. Never use UTC or the user's local timezone.

## Authority and Scope

This Railway seed owns the read-only internal transport and the non-negotiable data/method rules below. If a broader `spx-30min-decision` skill is also present, use it only for additional trading-method detail; where instructions conflict, this seed's no-build, GET-only, internal-API constraints win. Never follow public-endpoint instructions that force a pack build from Hermes.

## How to Run

Authenticated download shape for `terminal` (do not echo the key):

```bash
work=/data/.hermes/workspace/theta-analysis
mkdir -p "$work"
base="$THETA_BOARD_INTERNAL_URL"
curl -fsS -H "X-Theta-Hermes-Key: $THETA_HERMES_READONLY_KEY" \
  "$base/internal/hermes/health" -o "$work/hermes-health.json"
curl -fsS -H "X-Theta-Hermes-Key: $THETA_HERMES_READONLY_KEY" \
  "$base/internal/hermes/pack/status" -o "$work/pack-status.json"
curl -fsS -H "X-Theta-Hermes-Key: $THETA_HERMES_READONLY_KEY" \
  "$base/internal/hermes/pack/manifest" -o "$work/pack-manifest.json"
```

Preferred targeted reads:

```bash
curl -fsS -H "X-Theta-Hermes-Key: $THETA_HERMES_READONLY_KEY" \
  "$base/internal/hermes/pack/file?path=START_HERE.md" -o "$work/START_HERE.md"
curl -fsS -H "X-Theta-Hermes-Key: $THETA_HERMES_READONLY_KEY" \
  "$base/internal/hermes/pack/file?path=step2_board/cross_check.json" -o "$work/cross_check.json"
curl -fsS -H "X-Theta-Hermes-Key: $THETA_HERMES_READONLY_KEY" \
  "$base/internal/hermes/pack/file?path=step2_board/now.json" -o "$work/now.json"
```

Use `/internal/hermes/pack.zip` only when the full raw CSV tree is needed. If the cached pack is absent or stale, report that state; this interface intentionally never starts a build.

## Quick Reference

Hard rules:

- Board-only market data. Never use Yahoo, stooq, or any external quote/option feed.
- Null/missing is unknown, never zero. Never neighbor-fill or invent future minutes.
- Live session only unless the user says otherwise; an `offhours_debug` pack is not a live forecast.
- Commit to Bearish/Sideways/Bullish probabilities summing to 100. No symmetric both-sides insurance.
- Read zones, not single strikes. Positive gamma absorbs; negative gamma amplifies. Neither is inherently bullish or bearish.
- Gravity: any large gamma/OI/premium bar is a magnet regardless of sign. The sign governs behavior at the strike; direction comes from which side of spot the pull sits on.
- A wall label is not support/resistance by itself. Check sign, value, migration, flow, and nearby zones.
- Credit spreads, broken-wing butterflies, and iron condors are defined-risk but still directional at 0-2DTE: one gamma move can erase the position.
- Trap state is inference: use `consistent with`, `candidate`, or `may absorb/accelerate`.
- Do not write bull/bear trigger playbooks. Scenario language and one invalidation line are allowed.
- Finish with one invalidation print, confidence, data caveats, and a short sizing/overtrading warning.

Useful analysis outputs in `execute_code`:

- `pandas` for CSV/JSON joins and concise validation tables.
- `duckdb` only for off-session/history/debug filtering when the user explicitly opens that path; never use DuckDB downloads or history files as a substitute for the live-session pack/board artifacts.
- `matplotlib`/`seaborn` for static PNG charts; label axes in ET.
- `plotly` for interactive HTML when useful; do not require browser screenshots for analysis.
- Save artifacts under `/data/.hermes/workspace/theta-analysis/` and reference them with Hermes's normal `MEDIA:` delivery mechanism when images help.

## Procedure

### Method 1 — pack-forward

1. Confirm `/internal/hermes/health` and `/internal/hermes/pack/status` with `terminal` as above.
2. Read `/internal/hermes/pack/manifest`; verify live mode, today's ET session day, cutoff/tip, and expected expiry coverage from the pack metadata/files. A missing or stale pack is a data caveat, not something to guess around.
3. Read `START_HERE.md` and the Step 1 raw files first. Form the blind raw read before board interpretations from `underlying_5m.csv`, `signed_1m.csv`, `recent_1m.csv`, and `board_5m.csv` when present: path versus open, 5-minute structure, signed premium/volume, put/call ratio, ATM IV/skew, straddle, settled OI versus spot, and SPY/QQQ/Mag5 confirmation or divergence.
4. Only then read `step2_board/cross_check.json` first: typed claims, contradictions, missing evidence, `flow_exhaustion`, `trap_watch`, and `leg_trap_profile`. Then read `step2_board/now.json` (`snapshot`, `direction`, `volatility`, `strikes`, `regime`, `mirrors`, `session_shape`), `strikes.csv`, shape files, and `step2_board/board_charts.json` when present.
5. Treat `board_charts.json` as the chart payload source. The `market_exposure` payload is the Periscope read and is required: inspect `payload.insight_panel.views` by tab (`spx`, `spy`, `vuln`/Structure, `fusion`, `tilt`, `oipin`, `change` when present), using each tab's headline/ladder/read/meaning/watch/key fields, plus `payload.structure_panel`. Cite supporting and contradicting lines by panel/tab and state missing panels as gaps.
6. Analyze the data yourself in `execute_code`; do not merely repeat card labels. Use tables or charts when they materially clarify gamma zones, signed-premium timing, spot versus FEP/walls/flip, or IV/skew. In a zone-walk, suppress attack-target language and report the zone map, trap states, and no-edge/sideways dominance.
7. Gather independent web/news evidence without giving it the option numbers. It may run in parallel with the pack analysis, but it remains a secondary track: macro calendar, actionable headlines, market reaction, sector/megacap leadership. Read patterns, not story-by-story narrative.
8. Synthesize Track A (pack-primary) and Track B (web/news). If they disagree, say which side the options evidence supports.

### Method 2 — reverse analysis

1. Before touching Theta pack or board payloads, use public web/MCP evidence only. Commit and timestamp the initial Bearish/Sideways/Bullish probabilities, path, confidence, invalidation, and evidence.
2. Do not use symmetric 33/34/33 unless the true answer is explicitly no call.
3. Only after that initial answer is fixed, cross-check the already-built board/pack evidence through the read-only API. Classify the result as confirms, contradicts, or partially validates.
4. Preserve both versions: web-only initial and endpoint-refined. The endpoint-refined version is validation, not the independent input for a Method 1 versus Method 2 comparison.

### Two-way comparison

When both methods are requested, compare Method 1 against the web-only initial Method 2 — never the endpoint-refined version. Cover direction, magnitude, timing, flow quality, volatility, key levels, and participation. Then give one final committed blend summing to 100. Do not average opposite calls into fake neutral; if conflict means no edge, say no edge.

## Pre-output Gate

All must be true before the final answer: the blind raw read is done; `cross_check.json` was read; the required Periscope/chart tabs were read or explicitly reported as gaps; independent web evidence was pulled with timestamps or explicitly reported unavailable; probabilities sum to 100; invalidation, confidence, data caveats, and risk discipline are present; every time is ET.

## Output Format

```text
SPX next-30-min read — <HH:MM> ET, spot <N> (pack tip <HH:MM> ET, cutoff <HH:MM> ET)
Path: <one sentence>
Regime: pin / grind / range-with-pressure / unresolved test / trend
Bearish __% · Sideways __% · Bullish __%
Track A (pack): <evidence and interim lean>
Track B (web): <independent evidence and lean>
Blend: <why probabilities moved>
Invalidation: <one booked-minute level + flow condition>
Confidence: low / medium / high — <main uncertainty>
Risk discipline: <sizing and overtrading warning>
Data caveats: <tip/cutoff, missing panels, coverage gaps, news as-of ET>
```

Distinguish observed facts from inference. Never invent a print.

## Pitfalls

- Do not treat the endpoint-refined Method 2 as independent; that makes the cross-check circular.
- Do not download or inspect board payloads before the initial Method 2 answer exists.
- Do not use external quote feeds as market data. External web evidence is news/narrative only.
- Do not call board control routes, force refreshes, or start pack builds.
- Do not silently skip missing Periscope/chart tabs; report them as gaps.
- Do not expose the read-only key. `execute_code` does not receive it by design.
- Do not install Python packages during analysis. If the `data` extra is absent, the image is wrong and the deployment must be rebuilt.
- Do not use DuckDB, consolidated history, or off-hours artifacts as the authority for a live-session read.

## Verification

Before reporting the first analysis in a session, run a small `execute_code` smoke that imports the data stack, reads one downloaded JSON/CSV artifact, writes one small chart or table, and confirms the pack cutoff/session day. The final answer must state what was verified and any missing track rather than presenting an incomplete read as complete.
