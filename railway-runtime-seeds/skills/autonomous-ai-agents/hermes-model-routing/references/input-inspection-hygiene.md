# Input-inspection hygiene for mainland providers

Alibaba/Qwen runs a content inspection on the **input** before inference. When it fires, the API returns HTTP 400 `data_inspection_failed` ("Input text data may contain inappropriate content") and no model call happens. DeepSeek's native API filters at generation instead, so it refuses rather than 400s.

The failure mode that hurts is not the single 400 — it is persistence. Hermes resends the whole session on every turn, so once a trigger string sits in the transcript, every later turn of that chat fails, including requests about unrelated work (a config change, a fallback switch). The user sees "the model refused", `/retry` never helps (identical body), and the obvious guess — that the wording was offensive — is wrong.

## Diagnose

1. `grep -n data_inspection_failed ~/.hermes/logs/agent.log` gives the timestamp, session id, model, and base_url.
2. `~/.hermes/sessions/request_dump_*.json` holds the exact failing body when a dump exists.
3. Reproduce: POST that body to the endpoint with `max_tokens: 4`; expect 400.
4. Bisect the message list (prefix halves are enough) until one message alone reproduces it. In practice it is a tool result — a skill file or document that was read into the transcript.
5. Confirm the exact phrase by testing candidates one at a time. Test the system prompt alone too: memory and user-profile lines usually pass, so this clears them.

## What actually trips it

Observed: an explicit calendar date naming a politically sensitive event. The event name alone passed; the same name plus the date failed; the year alone passed. Treat the **date form** as the dangerous token, in both English and Chinese orders. Leader names in news copy were tolerated by the model, but were scrubbed anyway on the owner's instruction.

## Fix, in order

1. Rewrite the source file so it describes the category ("politically sensitive historical questions") instead of naming the event or its date. This prevents new poison.
2. Scrub existing history: back up `~/.hermes/state.db` with the sqlite backup API first, then replace the phrase across **all** text columns of all tables — `messages.content` is not enough; `messages.tool_calls` (tool arguments, including any script you wrote), `messages.reasoning`/`reasoning_content`, `state_meta.value`, `delivery_obligations.content`, `session_admissions.payload_json` all get resent or replayed. Rebuild `messages_fts` and `messages_fts_trigram` afterwards (`INSERT INTO <t>(<t>) VALUES('rebuild')`).
3. Scrub `~/.hermes/sessions/request_dump_*.json` as well.
4. Verify by replaying a previously failing body: expect 200.

## Pitfall that wastes a whole cycle

Hermes sends `reasoning_content` back to the provider on later turns (verified in a captured request body), so the model's own thinking about the phrase is itself an input that can trip inspection. Any analysis that spells the term out re-poisons the session one turn later.

Your own diagnostic script and its printed report do the same: writing a scrub script containing the phrase stores it in `messages.tool_calls`, and printing a scan report echoes it into the transcript. Build patterns from character classes or `\uXXXX` escapes (`r"J[u]ne\s*4"`, `r"\u5929\u5b89\u9580"`) so the script source never contains the literal, and have every script print counts only — never the matched text, never the replacement map.

Run the scrub **last**, as the final DB write before replying, then verify with a same-style escaped pattern check that prints numbers only.

## Session-level rule

A poisoned session cannot be rescued by retrying or by switching provider and back. `/new` is the cheap cure; the scrub above is the cure that keeps the history. Mechanical work (config, deploy, routing changes) should run in a fresh session or a delegated child so a long transcript never rides along.
