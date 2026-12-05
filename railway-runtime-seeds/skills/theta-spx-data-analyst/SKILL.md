---
name: theta-spx-data-analyst
description: "Run live Theta SPX two-method analysis."
version: "1.0"
author: "chrisicey0212-theta"
license: "Private"
platforms: [linux]
metadata:
  version: "1.0"
  repository: "chrisicey0212-theta/Hermes-agent"
  hermes:
    tags: ["theta", "spx", "data-analysis", "read-only", "trading"]
    category: "research"
    related_skills: ["parallel-deep-research"]
---

# Theta SPX Data Analyst Skill

Run Chris's ultra-short-horizon SPX analysis through the Theta Dashboard read-only Hermes API. This is a live-session data-analysis workflow, not a coding task, not a generic market essay, and not permission to control the board. It uses already-built board/pack artifacts for Method 1 and public web-first evidence for Method 2.

## When to Use

Use when the user asks for an SPX next-30-minute read, AI Analysis Pack analysis, Method 1, reverse/Method 2 analysis, two-way analysis, Theta board chart analysis, or for Hermes to act as the board data analyst. Do not use it for off-hours historical review unless the user explicitly names off-hours, replay, or history.

## Prerequisites

- `THETA_BOARD_INTERNAL_URL` and `THETA_HERMES_READONLY_KEY` must exist in the Hermes process environment.
- The Theta deployment must serve the authenticated routes `/internal/hermes/pack.zip`, `/internal/hermes/charts`, and `/internal/hermes/chart/{name}`. If chart routes return 404, report that the endpoint layer is not deployed; do not silently substitute the pack for Method 2.
- `execute_code` strips secret-looking variables. Authenticated downloads belong in `terminal` through `scripts/theta_readonly_fetch.py`; analysis of the downloaded files belongs in `execute_code`.
- Parallel MCP (`mcp__parallel__web_decisions`, `mcp__parallel__web_research`, `mcp__parallel__web_search`) and AlphaAI MCP are expected for the web-evidence track. If unavailable, say the read is degraded.
- Use America/New_York (ET) for every time. Never use UTC or the user's local timezone.

## How to Run

Use `terminal` for authenticated reads. The helper uses GET only, never prints the key, and writes files under the chosen workspace:

```bash
work=/data/.hermes/workspace/theta-analysis
mkdir -p "$work"
python3 /data/.hermes/skills/theta-spx-data-analyst/scripts/theta_readonly_fetch.py \
  --out "$work" \
  --include-pack-zip
```

For direct live chart cross-checks after the Method 2 initial answer exists:

```bash
python3 /data/.hermes/skills/theta-spx-data-analyst/scripts/theta_readonly_fetch.py \
  --out "$work" \
  --all-charts
```

Then use `execute_code` to inspect `ai-pack.zip`, `chart__*.json`, `live-charts.json`, CSV rows, parquet files when present, and to produce any tables or charts. Use pandas/polars/pyarrow for frame work and matplotlib/seaborn/plotly for visual outputs. DuckDB is only an off-session/history/debug convenience, never a substitute for live-session evidence.

## Quick Reference

Canonical chart names:

```text
market_exposure, cross_exec, session_fep, trap_warning, trend_strength,
volatility_meter, price_momentum, metric_strip, raw_mechanics, dex_vex,
session_flow, session_story
```

Required final contract for every SPX decision read:

```text
Bearish __% + Sideways __% + Bullish __% = 100%
Path: <one sentence>
Invalidation: <one print that moves about 10 points of probability>
Confidence: low / medium / high + main uncertainty
Data: ET timestamps for pack cutoff/tip, chart cache, and web evidence
```

## Procedure

### 1. Establish scope and access

1. State whether the user asked for Method 1, Method 2, or two-way analysis. Default to live MARKET session.
2. If Method 2 or two-way analysis is requested, commit the web-only initial Method 2 answer before opening any board/pack evidence. The agent cannot unsee board data, so in a two-way run this initial answer comes before Method 1 evidence too.
3. For Method 1 after that gate, run the helper without `--all-charts` first. Read `hermes-health.json`, `board-summary.json`, `pack-status.json`, and `pack-manifest.json` in `execute_code`. Do not open `live-charts.json` or `chart__*.json` until after any required Method 2 initial answer is committed.
4. Treat HTTP 401/503 as an integration outage and stop. Treat missing chart cache as `pending`; never treat it as neutral market evidence.
5. Verify live scope before analysis: live mode, today's ET session day, closed-minute cutoff, actual tip timestamp, and expiry/DTE consistency. Null/missing is unknown, never zero.

### 2. Method 1 — pack-forward analysis

1. Download the already-built canonical pack with `--include-pack-zip`. This surface never starts a pack build; if no already-built pack exists, report that state instead of forcing one.
2. In `execute_code`, open `ai-pack.zip` and read `START_HERE.md` and `step1_raw/README.md` first.
3. Form a blind raw-tape read from `step1_raw/` before opening board-derived outputs. Important raw inputs include `underlying_5m.csv`, `signed_1m.csv`, `recent_1m.csv`, and `spx_open_interest.csv` when present. `step1_raw/` contains no board output.
4. Only after writing the raw read, open the nested `step2_board.zip` and inspect `step2_board/cross_check.json` first. Then drill into `step2_board/now.json`, `step2_board/board_5m.csv`, `step2_board/strikes.csv`, and `step2_board/board_charts.json` as needed. Do not let board narrative replace the raw evidence.
5. Analyze zones, not single strikes: spot path, session shape, signed premium, NDF/FEP, gamma/DEX/VEX/CHEX zones, OI/pin gravity, volatility, aggression, participation, contradictions, trap profile, and missing evidence.
6. Run the independent web track with `mcp__parallel__web_decisions` for a typed next-30-minute vote plus AlphaAI macro/calendar/actionable/megacap checks. Use `mcp__parallel__web_research` for multi-hop synthesis. Record timestamps.
7. Synthesize with the pack as primary and web evidence as the macro/news overlay. If they disagree, say which evidence is fresher and which evidence is options-specific.

### 3. Method 2 — reverse web-first analysis

1. **Independence gate:** before reading chart status/payload values or the pack, use only public web/MCP evidence. Do not open `live-charts.json`, `chart__*.json`, `ai-pack.zip`, `now.json`, or board chart payloads yet.
2. Fire the web track promptly: `mcp__parallel__web_decisions` for the independent vote, `mcp__parallel__web_research` or `mcp__parallel__web_search` for macro/news narrative, and AlphaAI macro/calendar/actionable/SPY/QQQ/megacap checks when available.
3. Read news as reaction patterns: surprise versus expectation, Fed/inflation/growth/earnings/geopolitical type, immediate index reaction, yields, leadership, and whether the first move is accepted or rejected.
4. Public web reaction evidence is allowed for Method 2, but never use Yahoo, stooq, or any external quote/option feed as a substitute for the board's market data. Mark public reaction evidence as web evidence, not book evidence.
5. Commit and timestamp the web-only initial answer before touching Theta payloads:

```text
Method 2 reverse web-only initial read — <time> ET
Bearish __% · Sideways __% · Bullish __%
Path: <one sentence>
Confidence: low / medium / high
Invalidation: <one print/price reaction that moves about 10 points>
Evidence: <web/MCP evidence actually used, with ET timestamps>
```

6. Only after that initial answer is fixed, run the helper with `--all-charts`. Read the direct chart JSON in `execute_code`.
7. The `market_exposure` payload is the Periscope read and is required when available: inspect `payload.insight_panel.views` by tab (`spx`, `spy`, `vuln`/Structure, `fusion`, `tilt`, `oipin`, `change` when present), using each tab's headline/ladder/read/meaning/watch/key fields, plus `payload.structure_panel`.
8. Classify the endpoint cross-check as `confirms`, `contradicts`, or `partially validates` the web-only initial. Preserve both the web-only initial and endpoint-refined versions. The endpoint-refined version is validation, not independent evidence.

### 4. Two-way comparison

When both methods are requested, compare Method 1 against the **web-only initial Method 2**, never the endpoint-refined version. Cover direction, magnitude, timing, flow quality, volatility, key levels, and participation. Weight Method 1 more for fresh options-positioning questions; weight Method 2 more when fresh macro/public reaction occurred after the pack cutoff. Do not average opposite calls into fake neutral; if conflict means no edge, say no edge.

### 5. Final answer format

```text
SPX next-30-min read — <time> ET, spot <N if known>
Path: <one sentence>
Regime: pin / grind / range-with-pressure / unresolved test / trend
Bearish __% · Sideways __% · Bullish __%
  Bearish: <zone path>
  Sideways: <range and holding zones>
  Bullish: <zone path>
Method/track evidence: <compact evidence lines with ET timestamps>
Invalidation: <one print that moves about 10 points>
Confidence: low / medium / high + main uncertainty
Risk discipline: <one short overtrading/defined-risk warning>
```

## Pitfalls

- Never use POST, board control routes, pack-build triggers, `fresh=1`, or public dashboard control paths.
- Never print, paste, commit, or send `THETA_HERMES_READONLY_KEY`; use the helper and environment lookup only.
- Never invent future minutes, neighbor-fill missing minutes, or convert null/missing to zero.
- Do not use an `offhours_debug` pack as a live forecast input.
- Positive gamma absorbs; negative gamma amplifies. Neither is inherently bullish or bearish.
- Gravity: any large gamma/OI/premium bar is a magnet regardless of sign. Direction comes from which side of spot the pull sits on.
- Trap state is inference, never verified customer identity. Use `consistent with`, `candidate`, or `may absorb/accelerate`.
- Agreement is not proof; it matters only because Method 1 and initial Method 2 use meaningfully independent inputs.
- Do not write bull/bear trigger playbooks. Scenario language and one invalidation line are enough.
- 0DTE is defined-risk but still directional: widows/orphans exist on both sides, so no `long-some-cheap-ots` insurance language.

## Verification

Before sending the answer, verify all of these:

- Correct method/independence order was followed.
- Raw pack evidence was read before board narrative for Method 1.
- Method 2 initial probabilities were committed before any board payload values were read.
- Direct endpoint cross-check used `/internal/hermes/chart/{name}` data, not the pack ZIP.
- AlphaAI and Parallel evidence were attempted with timestamps, or degradation is explicitly stated.
- Probabilities sum to 100 and are not symmetric insurance.
- Every timestamp is ET.
- No secret value appears in the answer, files intentionally shown to the user, or command output quoted back.
