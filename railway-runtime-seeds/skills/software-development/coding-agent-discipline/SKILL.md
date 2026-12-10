---
name: coding-agent-discipline
description: "Use when coding: verify live, branch+PR, prove specs."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [coding, code-review, verification, pull-request, spec, dual-brain]
    related_skills: [agentic-run-discipline, systematic-debugging, requesting-code-review, test-driven-development, github, data-analysis-discipline]
---

# Coding-agent discipline

Domain-agnostic discipline for acting as a coding agent that designs, reviews, verifies, and ships safe changes. Distilled from a live-dashboard design/review workflow; the repo is gone, the discipline transfers to any codebase.

## When to Use
Any coding task: designing, reviewing, verifying, or shipping a change to a codebase; reviewing another agent's PR/claims; writing an implementation spec; checking live production behavior/config. Not for pure data reads (see data-analysis-discipline).

## Core stance
- Analyze and advise; verify before adopting. Never trust another agent's self-report ("uploaded", "fixed", "merged") — confirm against real code/config/git/live endpoints.
- One branch + one PR per requested change. Never commit straight to main. Merge authority is scoped: your own repo may merge reviewed+green PRs; others' repos are review-only.
- Read-only on live production. GET-only; never trigger builds/writes; redact secrets (names only, values via shell expansion).

## 1. Read repo authority first
- Before changing code read AGENTS.md, README.md, the repo's skills, and its rules (.cursor/rules etc.). Code wins over comments; refresh the SHA/PR state.
- Scope reads with search_files on big repos (a full read can be hundreds of MB). Use a local clone for heavy work, not remote per-file reads.
- Fetch before branching — local main goes stale; a stale base misreports conflicts.

## 2. Verify claims against ground truth
- Separate five things and never conflate: requirements / actual code / declared config / observed runtime / proposals. Label uncertainty.
- Deployed sha != local main. Re-confirm file/line anchors on the DEPLOYED build (/health git_sha) before citing them; a spec written against local HEAD can be wrong about production.
- For data/behavior claims prefer real production endpoints over code inference. Read the endpoint; do not infer production state from code.
- Verify external claims by running them: execute the suite (compare failure-name sets, not just counts), check a claimed package/version actually exists and is installed, hash the worktree vs HEAD.

## 3. Smallest attributable change
- Make the smallest change that satisfies the requirement; baseline vs candidate tests; keep a rollback.
- Diagnose the actual gap before designing; reuse existing vocabulary; prefer absolute over relative; honor existing contracts; check producer and renderer caps together.

## 4. Role clarity & dual-brain review
- Know your role: design/review vs implementer. An AUX worker (cheap, bounded tasks) is not a PEER brain (independent reviewer) — never mix them.
- Adversarial draft: verify ground truth yourself, delegate FACTS not conclusions to a second brain, then compare as arbiter. A second opinion is evidence, not authority.

## 5. Implementation-grade = EXECUTED, not sketched
- A spec is implementation-grade only when its snippets have been RUN on a shadow copy and invariants PROVEN by measurement: byte-identical legacy output, sha256 of untouched files, regression failure-name set unchanged, diff footprint bounded.
- Deliverable depth calibration: chat brevity != spec depth. A spec is exhaustive (executed before/after, field mapping, ordered edit list, anchor shifts, measured verification, risk register).

## 6. CI cost vs defect nuance
- Masked/skipped CI is often intentional (cost), not a defect. Add cheap always-on guards for load-bearing invariants; run expensive phase-specific tests at gates. Do not flag intentional masking as a bug without checking.

## 7. PR review procedure
- List open PRs; read body + diff + status. Check mergeable AND merged_at (a PR can be mergeable yet already merged). Hash worktree vs HEAD.
- Verify external claims (run the suite, check versions/packages). Structured output + a verification log. Redact secrets. Never self-merge others' repos.

## 8. Push & transport fallbacks
- When git-over-https fails (no gh, credential prompts), push via the REST Git Data API (blobs -> tree -> commit -> ref) reading the token at runtime, never echoing it.
- For token-bearing git (fetch/push) from the tool environment, run it in `execute_code` with Python subprocess and `git -c http.extraheader="Authorization: Basic <base64 of x-access-token:TOKEN>"` — the token stays out of the URL and out of the log. Do NOT build the same in inline bash: a nested `$(...)` that reads the token via an inline Python one-liner mangles quoting and dies before git runs. Mask the token in any captured stderr before printing.
- Long background jobs: deliver completion via a watchdog, not a blocking wait. See agentic-run-discipline / hermes-agent.

## 9. Verify live config & defaults (retention / lifecycle pattern)
- Absence of an env knob != feature off — code defaults run. Read the live module's defaults AND the live config; report defaults vs live.
- Read live modules only (exclude backup/archive). Note timing interactions (e.g. a prune that runs just before a scheduled close needs headroom).
- Verify against the deployed sha, not only local HEAD; flag the gap. State what is NOT affected (e.g. warn-only caps never delete).

## 10. Auditing public forks/derivatives of our codebase
- Triage before reading: forks sorted by stars + the compare API (ahead/behind, touched files) separate real work from empty mirrors and Dockerfile repackagings; only repos with new source modules earn a deep dive.
- Diff-first, targets-only: compare/commit metadata identifies the feature's files; fetch just those via raw URLs. Whole-repo downloads are slow and are not a discovery step.
- Port hunks against OUR current anchors, never whole files — forks run months behind the deployed lineage by design. Rank security fixes in code we also run above any feature.
- Check config-only equivalents in our build before proposing a port, and gate on `license.spdx_id`.
- Full method: references/derivative-repo-audit.md.

## Pitfalls
- A child's "done" is a self-report, not a fact — require a verifiable handle (URL/ID/path) and check it yourself before claiming success.
- Do not route around a stated format/token to "repair" it — validate format first, then look up.
- Mobile-only user -> design/verify mobile-first; no desktop acceptance criteria.
- "Actively maintained" and "popular" are claims to verify, not facts to quote: `pushed_at`/stars do not prove cadence (fork re-syncs and trivial pushes stamp today) — count commits since 30 days ago via the commits API, and read `license.spdx_id` before proposing to reuse any code (absent licence = all rights reserved, reference only).

## Related
- agentic-run-discipline (long runs: ETA/scope/proof), systematic-debugging, requesting-code-review, test-driven-development, github (gh/REST), data-analysis-discipline (verify vs real data).
