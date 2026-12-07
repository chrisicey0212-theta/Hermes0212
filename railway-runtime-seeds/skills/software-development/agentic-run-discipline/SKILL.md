---
name: agentic-run-discipline
description: "Use when running long autonomous work: ETA, scope, proof."
version: 1
author: Hermes Agent
license: proprietary
metadata:
  hermes:
    tags: [agentic, discipline, eta, scope, verification]
    related_skills: [simplify-code, theta-design-review-layer, hermes-model-routing, systematic-debugging]
---

# Agentic Run Discipline

How to run autonomous work for Chris: scoped, minimal, honestly timed, and done only when proven. Distilled from community Hermes coding packs (sno-ai/sno-station-skills, rlaope/oh-my-hermes; both MIT), adapted to this deployment's verify-first culture: we KEEP required verification gates and do not adopt their default-delete-security-checks stance.

## When to Use
Any autonomous run expected to exceed ~2 minutes (build, test suite, delegation, long proposal/synthesis), before declaring work done, or when reviewing agent-written code for scope and over-build. Not for quick one-shot answers.

## 1. Before a long run: evidence-based ETA
- Before any build/test/delegation/proposal run expected to exceed ~2 minutes, state an ETA RANGE from comparable past runs (e.g. "a similar proposal run took ~18 min; expect 15-25 min"), never a single-point guess.
- Name the main uncertainty driver (model latency, repo size, test suite).
- Measure elapsed; update once at a real milestone or material variance. Do not re-estimate on every poll.
- Prefer background job + completion notification over blocking; Chris should never have to ask "is it still running?".
- Model choice is part of latency: `auto` router mode is EXCLUDED for coding/agentic work (too slow even when output is better) — see hermes-model-routing.

## 2. Scope gate: build what Chris meant
- Before writing: restate the actual request in one line; name the observable result that distinguishes success from an easier proxy.
- After writing, audit against owner intent: missing meaning, unrequested work, stale claims, unreachable decisions, unsupported completion claims. Keyword overlap is not proof of intent preservation.
- Report unrelated defects without expanding the task. No scope creep; no unrequested hashes/checksums/ceremony.

## 3. Minimal-code ladder (stop at the first rung that holds)
1. Needs to exist? Only a guess about the future -> skip it, say so in one line.
2. Already in this repo? Grep before writing; reuse.
3. Stdlib does it? Use it.
4. Platform does it? (DB constraint over app code, CSS over JS.)
5. Installed dependency does it? Never add a dependency for what a few lines cover.
6. One line? One line.
7. Only then the minimum code that works.
- Cut mode after writing: abstraction with one implementation, knob nobody sets, dead "just in case" branch, duplicated responsibility, new path without retiring the old, failure swallowed into success.
- Keep: input validation at real trust boundaries, error handling that prevents data loss, the smallest functional check, and any gate this deployment requires.
- Tests: run the smallest relevant command proving the changed behavior; propose full suites as a question, do not run them by default.

## 4. Complete is earned
- "Done" requires the named acceptance check to have actually run and passed — not a flag, log line, or clean exit. Trace the entrypoint to an observable result.
- Planned work is not done. Report blockers honestly; never incomplete-as-complete.
- Handoff to a next session: record what remains and how to verify it; confirm the next session has the required skills/tools before continuing.

## Sources
- sno-ai/sno-station-skills (MIT): agentic-time-estimate, owner-intent-audit, less-is-more, handoff.
- rlaope/oh-my-hermes (MIT): evidence-before-done gates, per-lane model chains.
- Read 2026-12-07; adapted to this deployment, not copied.
