---
name: agentic-run-discipline
description: "Use when running long autonomous work: ETA, scope, proof."
version: 1
author: Hermes Agent
license: proprietary
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [agentic, discipline, eta, scope, verification]
    related_skills: [simplify-code, coding-agent-discipline, hermes-model-routing, systematic-debugging]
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

## Fan-out for multi-source study (batch, never drip)

When a task needs several sources studied — 3+ doc pages, repos, providers, spec files — fan out parallel `delegate_task` children in the FIRST pass: one child per disjoint source set, each goal naming the exact URLs/paths, each context repeating the full shared background (children know nothing of this chat). Do not open sources one at a time across turns and report as you go: Chris rejects piecemeal delivery ("do not give in piece") — the deliverable is ONE consolidated answer, and the investigation is the agent's to own, not a series of partial updates for him to assemble.

- Tell each child to extract ONE url per `web_extract` call when every page matters (multi-URL batches return only the first page's content; the rest come back empty).
- Pair source-reading children with an independent probe/debug child when the question also needs live verification; put both in one spawn.
- While children run, do only work that does not depend on them, then end the turn with a one-line status. Results re-enter as messages; do not poll transcripts.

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

## 5. Claims about past work products: measure, then answer
- When asked "why is X different from / longer than Y" about past artifacts, identify the
  EXACT artifacts first — do not answer from the most recent turn's context. A magnitude
  hint from the user ("about three times", "much shorter", "half the size") is a hard
  matching constraint: measure candidate pairs (chars/words/lines) and answer from the
  pair whose ratio matches. Answering from the nearest plausible comparison is a recall
  failure; the correction is "find it first" — locate the artifacts before answering.
- Report the measured numbers (chars/words/lines, tool calls fired), not adjectives. "~3x" is
  a claim to compute, not to estimate.

## 6. Recap visuals: external anchors, vision-checked (only when asked)
- Asked to chart or timeline a past run, rebuild times from external ground truth (GitHub `created_at`/`merged_at`, Railway deploy timestamps, git log) — chat session-DB message timestamps are processing-time and can be out of order vs message IDs; use them only to sequence conversational beats, never as axis anchors.
- Render a dark-theme phase timeline; alternate labels above/below the axis in two tiers per side so same-side boxes never collide; run `vision_analyze` on the PNG and fix overlaps/clipping before sending.
- Deliver on Telegram with a `MEDIA:` path and a 1–2 line caption — the image carries the detail. Only when Chris asks: his default is text and links, no unsolicited images.
See `references/run-recap-charts.md` for the full recipe; starter: `templates/phase-timeline.py`.

## Sources
- sno-ai/sno-station-skills (MIT): agentic-time-estimate, owner-intent-audit, less-is-more, handoff.
- rlaope/oh-my-hermes (MIT): evidence-before-done gates, per-lane model chains.
- Read 2026-12-07; adapted to this deployment, not copied.
