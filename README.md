# General Knowledge Search Agent

A portable agent configuration for general knowledge research powered by Parallel MCP or the Parallel API.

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

## Parallel setup

### MCP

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

For agents that support the `.agents/skills` convention, copy or reference:

```text
.agents/skills/parallel-general-research/SKILL.md
```

For other agent hosts, import the same file according to that host's custom-instruction or skill format.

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
