---
name: theta-dashboard-data-retention
description: "Verify dashboard data auto-delete and retention behavior."
version: "1.0"
author: "chrisicey0212-theta"
license: "Private"
platforms: [linux, macos, windows]
metadata:
  version: "1.0"
  hermes:
    tags: ["dashboard", "retention", "read-only", "verification"]
    related_skills: []
---

# Dashboard data retention / auto-delete verification

## When to Use
The user asks whether a dashboard auto-deletes its data, what is purged on what schedule, what knobs control it, or whether changing the sleep/wake (session open/close) schedule affects cleanup. Covers debug logs, live capture files, and the local cache / session history store.

## Procedure (in order)

1. **Read the retention functions in live modules only — exclude any `backup/` or archive tree** (that copy is an intentional archive, not the live path).
   Locate every function that deletes or prunes data, and record for each one: its default values, its run guard, and the exact deletion target (file pattern, directory, table).
   Typical pair: a log-retention function (size cap + age prune) and a capture-store retention function (age prune, off-hours only).

2. **Grep live modules for every retention knob.** Look for size caps, retention-day settings, keep-N settings, and the session-close trigger time.
   Record each knob's default and whether it is set in the deployed environment — a knob that is absent still runs on its Python default.

3. **Check the deployed service's environment variables (names only, values redacted).** Use the platform's read-only variable listing. Note which knobs are set versus falling back to defaults. Never print secret values; use shell expansion for keyed calls.

4. **State what is NOT auto-deleted.** Local cache / session history (manual delete control only), any warn-only size cap, today's active file, and the currently open log are typically excluded — verify each in code rather than assuming.

5. **Note timing interactions.** An age prune usually runs once per local day at a fixed off-hours time, shortly before the session-close action; if the close moves, keep the prune earlier so it still has headroom. Size-cap prunes run every disk-loop tick while the process is awake. State times in the timezone the schedule is declared in.

6. **Report defaults vs live knobs, what is deleted / on what schedule / what is excluded, plus one caveat line.**
   Code read from local HEAD may differ from the deployed production sha; flag the gap.

## Pitfalls (imperative + why)

- Do not assume no retention because no env var is set — Python defaults run. Knob absence means defaults are active, not that nothing is deleted.
- Do not treat a size-cap knob as a delete cap without reading its docstring — some are warn-only and never delete.
- Do not call build, export, or download routes while verifying retention — those kick builds; this task is read-only.
- Verify against the deployed code sha, not only local HEAD; retention modules are long-stable but flag the sha gap as a caveat.
- Use one declared timezone for every time you quote. Never print, paste, or log secret key values — shell expansion only.

## User preferences

- Short answer for casual checks; prose with reasons for substantial topics. No images unless asked — links only.
- Finish with: what changed, what's verified, what's left.

## Related

- `references/retention-defaults.md` — knob kind, default, module role, guard table.