---
version: "1.0"
author: "chrisicey0212-theta"
license: "Private"
---

| Knob | Default | Module | Guard / notes |
|---|---|---|---|
| `DEBUG_LOG_DIR_MAX_BYTES` | 2 GiB | `dashboard_debug.py` | Size cap; prunes oldest-first every disk-loop tick; never active / today's / last-5-min files |
| `DEBUG_LOG_RETENTION_DAYS` | 30 days | `dashboard_debug.py` | Age prune; once per ET day after 16:10 ET; exclusive lock + daily marker; never during cash session |
| `DEBUG_STALL_KEEP` / `DEBUG_STALL_RETENTION_DAYS` | newest 50 / 7 days | `dashboard_debug.py` | Stall dumps |
| `LIVE_PAINT_RETENTION_DAYS` | 30 days | `v30/live_paint_store.py::retain_consolidated_paint()` | Age prune; off-RTH only; never today's; writes replay-match summary before each delete |
| `LIVE_PAINT_CAPTURE_MAX_GB` | set live | `v30/live_paint_store.py` | Warn-only; never deletes |
| `AUTO_CLOSE_RELEASE_ET` | not set (default 16:10) | supervisor / debug | Age-prune trigger; ~5 min before the 16:15 ET sleep close |
| DuckDB cache / session history | not auto-deleted | manual DELETE ALL button | Excluded from retention |