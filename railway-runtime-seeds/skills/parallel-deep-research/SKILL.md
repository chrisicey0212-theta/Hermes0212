---
name: parallel-deep-research
description: "Run cited deep research with Parallel."
version: "1.0"
author: "chrisicey0212-theta"
license: "Private"
platforms: [linux]
metadata:
  version: "1.0"
  repository: "chrisicey0212-theta/Hermes-agent"
  hermes:
    tags: ["research", "parallel", "deep-search", "citations"]
    category: "research"
    related_skills: ["theta-spx-data-analyst"]
---

# Parallel Deep Research Skill

Run Perplexity-style deep research through Parallel MCP: multi-hop web investigation, cited synthesis, typed decisions, and follow-up verification. This is for research-grade questions, not simple facts or single-page extraction.

## When to Use

Use when the user asks for deep search, deep research, multi-hop investigation, a cited report, contested academic/theological/historical analysis, broad systematic coverage, or a typed probability/choice/score decision from current web evidence. For US financial ticker-linked news, check AlphaAI first and use Parallel to synthesize across sources. For simple facts, documentation, or straightforward pages, use the ordinary `web_search` / `web_extract` route instead.

## Prerequisites

- Parallel MCP must be connected and expose `mcp__parallel__web_research`, `mcp__parallel__web_decisions`, `mcp__parallel__web_search`, and fetch/search support tools when available.
- The Railway config expects `MCP_PARALLEL_API_KEY`; never print or paste the key. If the server is parked/unavailable, report that deep research is unavailable rather than silently falling back to shallow search.
- AlphaAI MCP is preferred for US market/ticker news. Use ordinary retrieval for simple lookups.

## How to Run

1. Frame the exact answer unit: question, time scope, geography/entity scope, desired output type, and what evidence would change the answer.
2. Decompose only when needed: independent sub-questions, not a large generic search plan.
3. Call `mcp__parallel__web_research` with the complete question and explicit citation requirement. Use low effort for a quick current-evidence pass, medium for normal deep research, and high only for genuinely broad/contested questions.
4. For a probability/choice/score question, call `mcp__parallel__web_decisions` in addition to narrative research. Treat it as evidence, not an oracle.
5. Inspect the cited sources. Use fetch/extract tools on load-bearing primary sources when the research result relies on a secondary summary, an exact number, a quote, a date, or a contested claim.
6. Run at most two focused follow-up rounds for contradictions, missing entities, stale dates, or source-quality problems. Pass prior response context when the Parallel tool supports it rather than restarting the whole question.
7. Synthesize with citations. Separate verified facts, inference, disagreement, and unknowns. Include timestamps for time-sensitive topics.

## Quick Reference

Choose the route:

```text
simple fact/page -> ordinary web search/extract
US ticker/macro news -> AlphaAI first, Parallel for synthesis
multi-hop or contested question -> Parallel web_research
typed probability/choice/score -> Parallel web_decisions + web_research
exact load-bearing quote/number -> fetch the primary source before relying on it
```

Output contract:

```text
Answer: <direct answer first>
Evidence: <source-backed facts with citations>
Judgment: <inference and confidence>
Disagreement/unknowns: <what remains unresolved>
As of: <ET timestamp for market/news; otherwise appropriate local date context>
```

## Procedure

### 1. Scope the research

Write one sentence internally: “The answer is uncertain unless we know X, Y, Z.” Use that to choose retrieval. Do not spend deep-research cost on a fact a simple search can answer.

### 2. Collect evidence

Prefer primary sources, official documentation, original papers, regulatory filings, direct transcripts, and dated market/macro sources. Use broad secondary coverage to discover entities and controversies, then verify the load-bearing claim closer to the source.

### 3. Resolve conflicts

When sources disagree, compare date, methodology, sample/population, definitions, incentives, and whether one source merely copies another. Do not average conflicting claims into false balance. Say which evidence is stronger and why.

### 4. Deliver

Lead with the answer, not the search process. Use citations beside claims. Keep the language style requested by the user. For finance/trading topics, commit when evidence supports a call and state invalidation; do not use symmetric both-sides insurance.

## Pitfalls

- Do not use Parallel deep research for simple facts already answerable by ordinary retrieval.
- Do not treat `web_decisions` output as automatically correct; it is one evidence track.
- Do not cite search-result snippets for exact quotes, numbers, or dates when the primary page is available.
- Do not expose API keys or internal environment values.
- Do not use deep research as a substitute for Theta board data in SPX analysis; for Method 2 it forms the independent web-first read before board validation.
- Do not keep looping broadly. Follow up only on contradictions, missing load-bearing evidence, or changed time scope.

## Verification

Before answering, verify that every load-bearing claim has a citation, time-sensitive claims have dates, source conflicts are disclosed, and the final answer states confidence plus what would change it. If Parallel MCP was unavailable, say so plainly and label the result as shallow-retrieval fallback rather than deep research.
