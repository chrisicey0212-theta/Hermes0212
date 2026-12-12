---
name: data-analysis-discipline
description: "Use when analyzing data: verify, cross-check, journal."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [data-analysis, verification, cross-check, live-data, calibration]
    related_skills: [terminal-data-probe, qwen-code-interpreter, coding-agent-discipline, grounded-citations]
---

# Data-analysis discipline

Verification discipline for live or freshly-fetched data (market feeds, telemetry, logs, APIs, datasets). Instrumental to search: it checks data collected for Chris before it is reported, and is not the agent's main job. Distilled from a live-options decision workflow; the instrument is gone, the discipline transfers to any "read fresh data -> form a defensible call" task.

## When to Use
Any task that reads fresh/live data and forms a defensible call or report: market/telemetry/log/API analysis, dataset exploration, "is this data current/healthy", multi-source verification, or a time-boxed decision from data. Not for pure code changes (see coding-agent-discipline).

## Core stance
- Accuracy over speed. The read CONFIRMS a thesis; it is not a race to predict. A slow correct read beats a fast wrong one.
- Never guess to fill a gap. If data is thin/stale/missing, report that state. An honest "unknown" beats an invented value.
- One full report, no piecemeal. Complete the main analysis uninterrupted; consider secondary evidence after; ship one merged result.

## 1. Verify access & scope before interpreting
- Probe the stack/access first (imports, versions, endpoint, auth, freshness). See terminal-data-probe.
- Confirm the live frame: session/day, cutoff/tip, latest timestamp, schema version, coverage. A timestamp alone is not health.
- Null / missing / partial != zero. Never fill from a neighbor or extrapolate a partial bucket. State the gap.
- Read the response envelope/schema first; print columns before indexing (schemas drift across builds). Live vs persisted frames at the same path can differ — filter on the column that actually exists.

## 2. Read-only on live sources
- GET-only. Never POST, never trigger builds/writes, never expose keys (shell expansion only).
- A 503 / "not built" means closed/unavailable, not "no data" — fall back to cached/historical planes; never force a build to get data.
- Distinguish states: connectivity != admission != coverage != usable != freshness. Report each; never collapse them.

## 3. Raw before derived (blind first read)
- Form an independent read from RAW data before looking at computed indicators/narrative. Once you see the derived answer you can no longer disagree with it — the cross-check collapses.
- Ground every claim in BOTH the producing code AND real fetched data. Recompute one key metric from raw to verify it explains the derived value. Live endpoint facts outrank skill prose; report drift.
- Two clocks / two cuts: different sources (or a live tick vs a booked close) at the same label can differ legitimately — label which clock each came from; do not score it as a contradiction.

## 4. Independent cross-check (multi-track / dual-brain)
- Use >=2 independent tracks (e.g. raw data + a second model + external context). They must not derive from each other.
- Independence gate: commit your independent answer (write-once timestamped) BEFORE consuming confirming evidence. Compare the committed initial vs the cross-check, never the refined call.
- A second model under the same API = partial independence (shared provider failure modes); a different provider is stronger for critical calls.
- Never blend two reads into a fake-neutral average. Name disagreements explicitly; tie-break by fresher observation or a raw re-read; unresolved -> cut confidence or lean neutral.
- Fast-changing faces go stale within a run — re-read them at merge time with their own as-of; never carry a frozen label into the final call.

## 5. Completeness gate (never incomplete-as-complete)
- Before sending, every required track must be present. If one is missing, say which — never present a two-track answer as three-track.
- Pre-output checklist: raw read done -> derived read done -> independent evidence pulled (with timestamps) -> tracks merged -> as-of stated -> gaps listed.

## 6. Decision journal & calibration
- Log every call: {id, as_of, window[start,end], probabilities, levels, invalidation, conflicts, sources/models}.
- Score later against the realized outcome (direction-match, breach of invalidation, net move). This calibrates tie-breaks and confidence empirically — without it the method cannot improve.
- Small-sample statistics are directional observations, never calibrated probabilities — label the sample size.

## 7. Output contract
- Probabilities as whole percentages summing to 100, sorted descending. Never decimals.
- Include: the call + probabilities, key levels/path, invalidation conditions, confidence + one-line uncertainty rationale, data timestamps (as-of), gaps (unknowns, never zero).
- Scenario language, not a playbook. Distinguish observed facts from inference ("consistent with" / "candidate cause", never "verified" without evidence).
- External/news context frames risk; it is never the timing signal and never supplies the primary numbers. Discount stale citations; a near-uniform external call = no signal.

## 8. Remote compute pattern
- A server-side sandbox cannot read local files or live endpoints. Extract locally, inline a compact data bundle into the remote call, and verify REAL execution (a "code executed" section), not prose alone. See qwen-code-interpreter.

## Pitfalls
- Column/time-key names drift across schema builds — list columns first, pick the time key by prefix; hardcoding crashes after the fetch is already spent.
- A partial last bucket / printing last minute is not full evidence — normalize per unit, quote as partial.
- Same-label conflicts between two measuring populations are unresolved, not averaged — name it, cut confidence.
- Re-fetching a build trigger too early spawns a second build — poll status instead.

## Related
- terminal-data-probe (stack readiness), qwen-code-interpreter (remote compute), coding-agent-discipline (verify vs real code/live), grounded-citations (cited sources).
