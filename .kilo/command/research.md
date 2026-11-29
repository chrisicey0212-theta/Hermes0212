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
4. Prefer the Parallel MCP `web_research` tool with `medium` effort; use `web_search` and `web_fetch` for gaps and primary sources.
5. Verify load-bearing claims against fetched sources, represent competing interpretations fairly, and state uncertainty.
6. Write the answer in the requested language with citations adjacent to the claims they support.

Never print or commit `PARALLEL_API_KEY`.
