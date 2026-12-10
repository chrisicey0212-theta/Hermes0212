---
name: theta-dashboard-data-retention
description: "Verify dashboard data auto-delete and retention behavior."
version: "1.0"
author: "chrisicey0212-theta"
license: "Private"
platforms: [linux, macos, windows]
metadata:
  version: "1.0"
  repository: "chrisicey0212-theta/Theta-dashboard"
  hermes:
    tags: ["theta", "dashboard", "retention", "read-only"]
    related_skills: []
---

# Theta Dashboard data retention / auto-delete verification

## When to Use
The user asks whether the dashboard auto-deletes its data, what is purged on what schedule, what knobs control it, or whether changing sleep/wake affects data cleanup. Covers debug logs, live paint captures, and the DuckDB cache / session history.

## Procedure (in order)

1. **Read the retention functions in live modules only — exclude `backup/`** (intentional archive, not the live path).
   - `dashboard_debug.py` — debug-log size cap and age prune.
   - `v30/live_paint_store.py::retain_consolidated_paint()` — live-paint age prune.
   Record each function's default values, run guards, and the exact deletion target (file pattern, directory).

2. **Grep live modules for every retention knob.**
   `DEBUG_LOG_DIR_MAX_BYTES`, `DEBUG_LOG_RETENTION_DAYS`, `DEBUG_STALL_KEEP`, `DEBUG_STALL_RETENTION_DAYS`, `LIVE_PAINT_RETENTION_DAYS`, `LIVE_PAINT_CAPTURE_MAX_GB`, `AUTO_CLOSE_RELEASE_ET`. Record default and whether each is set live.

3. **Check live Railway variables (names only, values redacted).**
   `mcp__railway__list_variables` for the Theta Dashboard service. Note which knobs are set versus falling back to Python defaults. Never print secret values; use shell expansion for keyed calls.

4. **State what is NOT auto-deleted.**
   DuckDB cache / session history (manual DELETE ALL button only); `LIVE_PAINT_CAPTURE_MAX_GB` is warn-only and never deletes; today's ET file and the active log file are never pruned; stall dumps keep newest 50 / max 7 days.

5. **Note timing interactions.**
   The age-prune runs once per ET day after 16:10 ET — about five minutes before the 16:15 ET sleep close. If moving the close, give the prune headroom; size-cap prunes run every disk-loop tick while awake.

6. **Report defaults vs live knobs, what is deleted / on what schedule / what is excluded, plus one caveat line.**
   Code read from local HEAD may differ from the deployed production sha; flag the gap.

## Pitfalls (imperative + why)

- Do not assume no retention because no env var is set — Python defaults run (30 days / 2 GiB / 16:10 ET). Knob absence means defaults are active, not that nothing is deleted.
- Do not treat `LIVE_PAINT_CAPTURE_MAX_GB` as a delete cap — its docstring states warn-only; it never deletes.
- Do not call pack build/download routes while verifying retention — those kick builds; this task is read-only.
- Verify against the deployed code sha, not only local HEAD; retention modules are long-stable but flag the sha gap as a caveat.
- Use ET for every time. Never print, paste, or log secret key values — shell expansion only.

## User preferences

- Short answer for casual checks; prose with reasons for substantial topics. No images unless asked — links only.
- Finish with: what changed, what's verified, what's left.

## Related

- `references/retention-defaults.md` — knob, default, module, guard table.
