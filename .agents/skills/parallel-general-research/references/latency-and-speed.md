# Latency and speed reference

Measured timings and speed rules for Parallel-based research, recorded from a live contested-theology report (Daniel authorship deep dive, 2026-11-29). Use this to keep end-to-end report time low without sacrificing evidence quality.

One further latency lever outside the Parallel pipeline itself: **output language**. Synthesizing the final report in a language different from the bulk of the evidence (e.g. translating English scholarship into Chinese) is a significant fraction of writing time. Per the skill's language rules, output defaults to English unless the user explicitly requests another language.

## Measured timings from a real deep-dive report

Total elapsed, user request to delivered report: about 5 minutes, in a session that had to discover everything from scratch. Breakdown:

| Phase | Time | Notes |
|---|---|---|
| Skill reading + MCP schema discovery | ~1.5–2 min | Reading SKILL.md, templates, and probing MCP tool schemas with trial calls. Pure overhead — avoidable. |
| Parallel `web_research` execution | ~2 min wall | 3 calls run **concurrently** (2× high + 1× medium). The high-effort calls each fanned out internally into 30+ searches and 5–9 page opens. Run serially this phase alone would have been 5–6 minutes. |
| Result processing | ~1 min | Raw response envelopes are 25–35k chars of JSON each. Reading the raw envelope into context is wasteful; extracting only the final message text is fast. |
| Report writing | ~1 min | Single-pass write of a long report. |

The Parallel-side compute (phase 2) is the floor: a `high` effort research call takes 1–3 minutes because it performs dozens of searches. Everything else is host-agent overhead and is compressible toward zero.

## Speed rules

1. **Run independent research calls concurrently, never serially.** For a contested multi-part question, launch the research calls the chosen pattern prescribes in parallel rather than one after another. This is the single biggest win: wall time becomes the slowest single call instead of the sum. Concurrency does not change the call budget or which pattern applies — Pattern C still uses targeted retrieval first and research as cross-check where that is what the evidence requires — and per-call charges are unchanged; it only compresses wall time. The standalone Python runtime (`gksa/agent.py`) dispatches batched tool calls concurrently, so this rule applies there as well as in MCP hosts.
2. **Decompose once, then fire.** Write the 2–4 subquestions directly from the user's prompt — do not spend a round-trip on a pilot search "to see what's out there." The high-effort calls do their own broad searching internally.
3. **Skip schema discovery, not availability checking.** The Parallel MCP tool surface is small and stable; the schemas are reproduced below. Do not trial-call tools or re-read schemas per call to learn them. Do still confirm once that the tools you need are present in the connected catalog — anonymous or filtered connections can omit tools like `web_research` — either from the session's known catalog or because the first real call fails.
4. **Never read raw response envelopes verbatim into context — use the standard compaction tool.** A `web_research` response is a JSON envelope with a search trail (`web_search_call` items) plus one `message` item, typically 3–5x larger than the answer it carries. The standard processing tool is `gksa/envelope.py` in this repository (`python -m gksa.envelope response.json` writes `response.compact.json`; also importable as `compact_response`). It extracts the message `text` with positional citations (which passage each source supports) **and** a compact search trail — the queries run and pages opened. The trail matters: the research patterns require inspecting which queries ran and which pages were opened, and citations alone do not show that. Generic JSON tools (jq, gron, jmespath) can slice these envelopes but do not know the schema; prefer the repo tool when it is available, and replicate the same extraction programmatically when it is not. The standalone runtime applies this compaction automatically in `_postprocess` before the envelope reaches the model.
5. **Match effort to the question, not the topic's importance.** `high` is only needed for questions requiring extensive source comparison. A typical deep dive needs at most one or two `high` calls; supporting questions run fine at `medium`. Cost scales steeply (roughly low $10 / medium $50 / high $250 per 1,000 calls) and so does latency.
6. **Write the report in one pass.** Outline mentally, write once. Do not draft sections iteratively in the file.
7. **Use `previous_response_id` for follow-ups** instead of re-launching broad research; if ZDR disables statefulness, restate prior context in a self-contained follow-up prompt.
8. **Skip `web_fetch` verification only for non-load-bearing claims.** When time matters, prioritize fetches for the 2–3 claims the whole report stands on.

## Parallel MCP tool schemas (as of 2026-11; verify only if a call fails)

- `web_search(objective, search_queries, ...)`: raw search results/excerpts. `search_queries` required, 1–5 short keyword strings of 3–6 words; put source-type and freshness instructions in `objective`.
- `web_fetch(urls, objective, ...)`: extract content from up to 20 URLs. Keep `objective` under 200 characters.
- `web_research(input, reasoning_effort, previous_response_id)`: synchronous research subagent. `input` up to 20,000 chars; `reasoning_effort` is `low|medium|high|auto`. Returns the JSON envelope described above.
- `web_decisions`, `image_search`, `search_vertical`, `find_verticals`: auxiliary; rarely needed for general research.

When calling via MCP, arguments go in the tool-call arguments object; for direct REST fallback, see section 3 of the main skill.
