---
description: Research a question with Parallel web evidence
agent: code
---
Use the `parallel-general-research` skill to research this request:

$ARGUMENTS

Follow the skill rather than answering from memory:

1. Infer the output language and evidence standard; ask one clarification only if a missing detail changes the research direction.
2. Read `SKILL.md` and the matching `references/` template before searching.
3. Decompose the question, then search English sources and Chinese/original-language sources where they add evidence.
4. Match effort to the question: `web_research` with `low` for a simple fact, `medium` for a normal report, `high` only for contested or broad synthesis. When the user supplies URLs, call `web_fetch` before searching. For breaking news, start with `web_search` for freshness and source diversity, then use `web_research` at `low` or `medium` effort only as a synthesis cross-check; otherwise use `web_search` for gaps. Fall back to the direct Parallel API if the MCP server is unavailable.
5. Verify load-bearing claims against fetched sources, represent competing interpretations fairly, and state uncertainty.
6. Write the answer in the requested language with citations adjacent to the claims they support.

Never print or commit `PARALLEL_API_KEY`.
