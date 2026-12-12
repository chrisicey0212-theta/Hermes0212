---
version: "1.0"
author: "chrisicey0212-theta"
license: "Private"
---

| Knob kind | Default | Module role | Guard / notes |
|---|---|---|---|
| Log-dir size cap | e.g. 2 GiB | debug/log module | Size cap; prunes oldest-first every disk-loop tick; never the active, today's, or last-5-min files |
| Log-retention days | e.g. 30 days | debug/log module | Age prune; once per local day at a fixed off-hours time; exclusive lock + daily marker; never during the live session |
| Stall-dump keep / days | e.g. newest 50 / 7 days | debug/log module | Stall dumps only |
| Capture-retention days | e.g. 30 days | capture store (`retain…()` function) | Age prune; off-hours only; never today's; writes a replay-match summary before each delete |
| Capture size cap | set live | capture store | Read the docstring: warn-only knobs never delete |
| Session-close trigger time | unset → built-in default | scheduler / supervisor | Age-prune trigger; sits ~5 min before the session close it precedes |
| Local cache / session history | not auto-deleted | manual delete control | Excluded from retention |

Replace each example default with the value the code actually carries; the table is a template for the check, not a source of truth.