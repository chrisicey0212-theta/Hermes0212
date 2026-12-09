# Safe history scrub (provider input-inspection recovery)

Use when a saved conversation repeatedly trips the main provider's input
inspection and every turn falls back. The poison lives in persisted history
(state.db messages/reasoning/tool_calls, state_meta caches, delivery_obligations,
session request-dump JSONs, cache/pruned tool-output files) and is replayed on
each turn. Cleaning only the live window is not enough.

## Core rule: never let the cleanup re-introduce the trigger

The scrub tool call is itself stored in history and sent to the main model.
If the code or reasoning spells the offending literal, you re-poison the very
rows you are cleaning (whack-a-mole). Therefore:

- Build EVERY search pattern from codepoints inside execute_code, e.g.
  `chr(0x....)+chr(0x....)`, never a pasted literal and never a `\uXXXX`
  escape in source (escapes can decode back to the literal on replay).
- Do not write the offending phrase in natural-language reasoning either;
  refer to it abstractly ("the trigger phrase"). Reasoning is persisted.
- Print only counts / rowids / table+column names, never matched text.

## Procedure

1. Back up state.db first via the sqlite3 backup API to scratch.
2. Read-only scan all non-FTS tables, all TEXT columns, to locate hits
   (table, rowid, column, session_id). Separate the real content trigger
   from the benign ASCII error-name string; the error name is not the
   inspection trigger and referencing it in diagnostics is harmless.
3. Replace each matched span with a neutral marker (e.g. "scrubbed") via
   parameterized UPDATE. Cover messages, state_meta, delivery_obligations.
4. Rebuild the FTS virtual tables (messages_fts, messages_fts_trigram) with
   `INSERT INTO <vt>(<vt>) VALUES('rebuild')`. Their shadow tables
   (*_data/_idx/_docsize/_config) are not rebuildable directly — skip them.
5. Scrub session request-dump JSONs and cache/pruned files the same way
   (read, regex-sub, write). Replacing inside JSON string values keeps them
   valid.
6. Re-scan with codepoint-built patterns; confirm trigger hits = 0 in DB
   and files. New rows from the current turn may appear between passes —
   loop until stable.

## Aftercare

- A fresh session (/new) is the guaranteed clean slate; the scrub cleans
  persisted history so replays stop failing.
- Record the durable hygiene rule (keep self-deprecating language-ability
  claims out of all model-bound text) in the routing skill, not in memory.
