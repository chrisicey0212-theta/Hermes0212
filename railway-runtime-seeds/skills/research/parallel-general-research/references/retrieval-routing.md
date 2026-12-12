# Retrieval routing: host-native search vs Parallel vs fusion

How to decide which retrieval engine serves which part of a research task. Read this together with the host-native search split in SKILL.md section 2; this file adds the decision detail and documents what Parallel is actually good at.

## 1. What Parallel's strengths are

Parallel is built as a retrieval and research layer **for AI agents**, not for humans, and its design choices follow from that:

- **Objective-based querying.** You state what you want the evidence *for* (the objective) plus short keyword queries, rather than hand-crafting one perfect keyword string. The engine interprets research intent — closer to delegating to a research assistant than to querying a search box.
- **Multi-hop internal fan-out.** A single `web_research` call decomposes the question and runs dozens of searches internally (30+ observed in practice at high effort), then synthesizes with inline citations. The host does not pay the orchestration cost of that fan-out itself.
- **Character-level citations.** Answers come with citation annotations at exact character offsets, so claims can be verified against sources programmatically — the reason `gksa/envelope.py` can extract auditable evidence instead of prose soup.
- **A dedicated Extract API.** Parallel, Exa and Tavily have extraction; Perplexity is search-only. Extraction is what makes primary-source verification cheap: exact wording from a known URL without scraping.
- **Deep research as a service.** The Task API (`pro`/`ultra`) produces **cited** research reports from a natural-language question — every load-bearing claim carrying its source URL and date, checkable against the cited page — compressing hours of manual research into minutes, asynchronously.
- **Cost-performance position.** Per Parallel's published agentic benchmarks (parallel.ai/benchmarks, September 2026, LLM-judged):

  | Benchmark | Parallel result | Best competitor comparison |
  |---|---|---|
  | SimpleQA Verified (fact-seeking) | 97% accuracy at ~$28–45 per 1k requests | Perplexity frontier 95% at ~$20; Tavily frontier 92% at ~$61; at the low-cost tier Parallel Fast 94% at $2 vs Perplexity low-cost 94% at $5.5 |
  | BrowseComp (persistent hard-to-find browsing) | Advanced 74% at ~$399/1k — matching Perplexity frontier's 74% at $275; the low-cost tier is far cheaper for similar accuracy (Fast 44% at $12 vs Perplexity 46% at $37) | Exa frontier 70% at ~$971 |
  | WideSearch (breadth) | Advanced 57.6% at ~$692/1k; Turbo 44% at ~$10 | competitors cost more at comparable scores |

  Treat these as vendor-published figures, not independent audits — but they are consistent with what this repository's usage shows: Parallel's edge is not a unique trick, it is **research-grade accuracy at a lower price point, plus agent-native plumbing** (objectives, extraction, typed citations) that general search APIs do not offer. Perplexity remains faster as a consumer product for simple one-shot questions; Parallel is the stronger engine when a question needs persistent multi-step evidence gathering.

## 2. Decision matrix

| Situation | Route |
|---|---|
| Simple or current fact; single missing angle; freshness check | Host-native engine (free, instant) — one call, done |
| Known URL or user-supplied URL; exact wording needed | Host-native page reader, or `web_fetch` if the host reader fails |
| Verification read of one high-authority page | Host-native page reader |
| Multi-hop synthesis across many sources (the question has 2+ hops) | Parallel `web_research` medium |
| Contested academic/theological/historical question needing systematic coverage | Parallel `web_research` medium/high, decomposed into concurrent subquestions |
| Broad deep-dive report, minutes of latency acceptable | Parallel Task API `pro`/`ultra` |
| Host engine returns thin or no results | Escalate to Parallel — thinness is the escalation signal, not topic type |
| Standalone Python runtime (no host engine exists) | Parallel for everything |

The governing principle: **retrieval cost should scale with synthesis depth.** A fact that can be confirmed with one page read must never pay a `web_research` price; a contested question must never be answered from snippets alone.

## 3. The fusion pattern

The strongest default for substantial questions is a two-layer fusion:

1. **First layer — host-native orientation (free).** One or two native searches to orient: correct terminology, confirm the question is understood (including homophone-corrected titles), identify the canonical primary sources and the shape of the controversy. Also handles any sub-question that is a simple lookup.
2. **Second layer — Parallel deep investigation (paid, concurrent).** The interpretive core: decompose into subquestions, fire concurrent `web_research` calls, compact the envelopes, verify load-bearing claims.
3. **Third layer — host-native verification (free).** Fetch the 2–5 primary/high-authority pages the synthesis depends on, using the host reader. This is what happened in practice for the Les Misérables question: orientation and the primary text (BnF original French) came entirely from the first layer, and Parallel was never needed — proof that the fusion should always *start* free and only escalate.

Escalate a layer only when the current layer cannot reach the evidence standard. Never start at Parallel for a question the first layer can close.

## 4. Cost discipline recap

Published list prices as of November 2026 (check docs.parallel.ai before quoting): Responses low/medium/high ≈ $10/$50/$250 per 1k successful requests; Task pro/ultra ≈ $100/$300 per 1k runs; Search fast ≈ $1/1k; Extract ≈ $1/1k URLs. Host-native retrieval costs nothing. The routing rules above exist so that Parallel spend concentrates on the questions where its multi-hop synthesis is actually the difference-maker.
