---
name: research-to-implementation-spec
version: 1.0.0
description: "Use when cited research must become an executable spec."
author: chrisicey0212-theta
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [research, citations, spec, planning]
---

# Research → implementation spec

Instrumental to search: this is where collected, cited evidence is packaged for execution. Chris researches and verifies here, then hands the spec to a coding agent (an `editor`-route subagent). The deliverable is not a vibes summary: it is a spec the implementer can execute without re-deriving the reasoning.

## When to use

- "Research X and tell me if it is true" → cited answer, no spec.
- "Draft a proposal for Y" → spec below.
- Any dashboard change that starts as a design idea rather than a bug report.

## Answer shape (research only)

1. The answer in two or three sentences up front — committed, not hedged.
2. Evidence: claim → source → publication date → what it actually says. Primary sources first (vendor docs, filings, repo code, live endpoints).
3. Confidence per claim, and an explicit "could not verify" list. Never pad it into false balance.
4. For live-data claims, the ordering is the authoritative live source → verified MCP/news → web. Never invent numbers or headlines.

## Spec shape ("draft a proposal")

```
# <title>
Status: draft | Date: YYYY-MM-DD | Owner: Chris

## Problem
What breaks or what is missing, and why now. One paragraph.

## Verified facts
Numbered. Each with source + date. Mark inference as inference.

## Open questions
What could not be verified, and what would settle it.

## Options
2–3, each with cost, risk, blast radius, and what it rules out.

## Recommendation
One option, committed, with the condition that would change the answer.

## Implementation plan
Files/modules to touch (real paths from the repo), data or contract changes,
flags, migrations, and the order to do them in. Note what must NOT change.

## Acceptance criteria
Observable checks: commands, smoke tests, endpoint responses, live-system behaviour.

## Rollout / rollback
Ship order, health checks, and the one-step revert.

## Out of scope
```

## Handoff

- Write the spec to the repo as `docs/proposals/YYYY-MM-DD-<slug>.md`, commit on a branch, open a PR — that is the review surface.
- Optionally mirror it as a GitHub issue with the acceptance criteria in the body, since the implementer and the `github` MCP read issues directly.
- Keep evidence links in the spec: the implementer often needs to re-read the source mid-build.

## Handoff prompt grade: implementation, not blueprint
A handoff prompt must be executable without re-deriving the design. Chris judges a prompt by whether the implementer can build it directly; a high-level blueprint (design tokens, component list, principles, acceptance wishes) produces a product he rejects. Required content:
1. Exact target files and functions, with line anchors re-confirmed on the DEPLOYED sha (`/health git_sha`), not a stale local clone.
2. An ordered edit list: per amendment, the current code (before) and the replacement code (after), or the precise new function/CSS block to insert and where.
3. Payload field → UI element mapping table (which existing field feeds which cell/bar/label), so no new metric is invented and no other tab's final is recomputed.
4. Concrete selectors/ids, class names, numeric tokens (px, hex, row height) taken from the agreed visual target, not adjectives.
5. Exact verification commands and expected outputs (curl endpoints, pytest paths, render checks), plus the invariants that must NOT change.
A visual HTML mockup is the design contract; the prompt still has to translate it into file/line-level amendments. Attach the mockup AND the edit list — never the mockup alone.

## Pitfalls

- A spec that restates the idea without file-level targets makes the implementer guess; the guess is where scope creep enters.
- A blueprint-grade prompt (principles + component names + checklist, no before/after code or line anchors) is not an implementable handoff; it reads as complete but cannot be implemented as written.
- Do not resolve open questions by assertion. If a number is unknown, say unknown and name the experiment.
- Check the claim against the repo before writing it: docs and code drift (a `railway.toml` may no longer be read, a flag may be dead).
- Never hand a spec that contradicts a standing player rule in the target repo's AGENTS.md — read it first.
