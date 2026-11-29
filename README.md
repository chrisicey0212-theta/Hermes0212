# General Knowledge Search Agent

A runnable Python research agent and a portable skill for general knowledge research. The Python CLI uses the Parallel REST API for web evidence and an OpenAI-compatible model for planning, source assessment, and synthesis.

The repository is designed for agents that need stronger web search, source evaluation, citation discipline, and bilingual English/Traditional Chinese research behavior.

## Contents

- [`.agents/skills/parallel-general-research/SKILL.md`](.agents/skills/parallel-general-research/SKILL.md) — the main reusable skill.
- [`AGENTS.md`](AGENTS.md) — repo-level operating instructions for agents using this repository.

## What the agent does

1. Understands the user's purpose before searching.
2. Decomposes broad questions into answerable subquestions.
3. Selects the appropriate Parallel tool or API endpoint.
4. Searches English and Chinese sources when relevant, including Traditional and Simplified Chinese query variants.
5. Prioritizes primary, academic, official, and high-quality sources.
6. Cross-checks contested claims and represents competing interpretations fairly.
7. Writes the final report in the user's selected language with adjacent citations.
8. Tracks cost and latency by choosing the cheapest suitable research path.

## Run the agent

Requires Python 3.10+. Install from this repository and set `LLM_API_KEY` and
`PARALLEL_API_KEY` through your shell or secret manager:

```sh
python -m pip install .
export LLM_MODEL=gpt-4.1-mini
gksa "請整理但以理書成書年代的主要爭議" --lang zh-Hant --depth report -o report.md
```

`LLM_BASE_URL` defaults to `https://api.openai.com/v1`. For Gemini's OpenAI-compatible
endpoint, use `https://generativelanguage.googleapis.com/v1beta/openai/`; for
OpenRouter, use `https://openrouter.ai/api/v1`; for DeepSeek, use
`https://api.deepseek.com`. Set `LLM_MODEL` to the provider's tool-capable model ID.
`--llm-base-url` and `--llm-model` override the corresponding environment variables.
Use only providers you trust with your question and the selected web evidence.

The CLI writes Markdown to stdout unless `-o` is supplied, and reports Parallel costs
on stderr (not LLM provider costs). If it needs a clarification, it prints one
question without researching or creating an output file. Rerun with the original
question and `--clarification "your answer"`. Language and depth are inferred
unless specified; use `--depth quick|overview|report|dossier` to override depth.
Task API deep research is opt-in via `--allow-async`; it can take minutes and adds
cost. This standalone CLI does not connect to MCP or a native search engine and
requires `PARALLEL_API_KEY`. If an endpoint fails during research, it can try another
Parallel endpoint or source and report what it was unable to verify.

### How the Python runtime works

1. It loads the canonical skill as its system prompt and asks the model for a research contract, subquestions, and a language-specific query plan.
2. A bounded Chat Completions tool loop calls Parallel Search, Extract, and Responses, with the optional asynchronous Task tool. Search and synthesized research are leads, not sources the model may cite directly.
3. Extract gives successfully read pages stable source IDs; the runtime checks final citation IDs and replaces them with actual fetched URLs. The model still judges whether those sources support the surrounding claims.
4. Exact USD usage metadata takes precedence; otherwise the client estimates charges from REST usage counts and Parallel list prices.

For Bible studies, the agent automatically chooses a [book, passage, or scholarly-controversy template](.agents/skills/parallel-general-research/references/bible-study-patterns.md)
and adds a series-finale guide when the request calls for a retrospective or a closing session. It keeps the requested passage central, uses English and Chinese sources when requested, and distinguishes textual observations, scholarly interpretations, and application.

Run mocked tests without API keys: `python -m unittest discover -s tests -v`.

## Parallel setup

### MCP

Use MCP when installing the skill in an agent host that supports it.

Parallel MCP endpoint:

```text
https://mcp.parallel.ai/mcp
```

Authenticated MCP endpoint for clients that support OAuth:

```text
https://mcp.parallel.ai/mcp?login
```

The authenticated connection enables `web_research` and higher limits. Unauthenticated access can still use lower-rate `web_search`, `web_fetch`, `web_decisions`, and `image_search` in supported modes.

### API

Direct API integrations use these primary endpoints:

| Purpose | Endpoint |
|---|---|
| Search | `POST https://api.parallel.ai/v1/search` |
| Extract / fetch URLs | `POST https://api.parallel.ai/v1/extract` |
| Synchronous research answer | `POST https://api.parallel.ai/v1/responses` |
| Asynchronous deep research | `POST https://api.parallel.ai/v1/tasks/runs` |
| Task result | `GET https://api.parallel.ai/v1/tasks/runs/{run_id}/result` |

Never commit API keys. Use environment variables or the host secret store.

## Skill installation

For agents that support the `.agents/skills` convention, copy or reference the whole skill folder, including `SKILL.md` and its `references/`:

```text
.agents/skills/parallel-general-research/
```

For other agent hosts, copy the whole folder when the host supports file access. If the host accepts only one instruction file, do not import `SKILL.md` alone: merge the relevant `references/*.md` contents into that copy or adapt the links to accessible URLs/files first.

## Intended research workflow

Use the skill for Bible study, theology, psychology, history, education, culture, news, public affairs, and other general knowledge research. The expected pattern is:

```text
understand purpose → plan subquestions → search bilingually → read authoritative sources → cross-check → synthesize in the selected language → cite and state uncertainty
```

The agent should not blindly paste a generated research answer. It should inspect citations, verify load-bearing claims, and independently synthesize the final response.

For contested academic or historical questions, the skill uses a deep-research scaffold inspired by high-quality Gemini-style reports: frame the object before the controversy, reconstruct how expert positions evolved, group independent evidence clusters, compare the strongest opposing cases, assess new empirical methods separately, and finish with a cumulative confidence-weighted evaluation.

## Cost awareness

Parallel pricing is usage-based. Prefer lower-cost search or low/medium Responses effort for ordinary questions; reserve high effort or Task API deep research for genuinely broad or complex reports. When exposed by the MCP, exact cost metadata in `_meta["parallel/usage"]` overrides estimates.

See current pricing: <https://docs.parallel.ai/getting-started/pricing>
