# Upstream update cadence (monitor + 3-day absorb + ecosystem scout)

> **SUPERSEDED (Chris, 2026-12-13): upgrades are ON-DEMAND only.** `upstream-absorb-3day` REMOVED; `daily-upstream-monitor` PAUSED; `memory-consolidation` (06:00) stays. Do NOT re-create auto-absorb/monitor jobs. The cadence below is historical. Future approach (next time): full upstream absorption + inject railway files/memory/SOUL, skipping heavy operator-patch reconciliation.

Three separate jobs, deliberately split so a deploy-restart cannot lose the work:

| Job | When (HKT) | Purpose |
|---|---|---|
| `daily-upstream-monitor` | 05:00 daily | Cheap change detector; acts early ONLY on a MAJOR change |
| `upstream-absorb-3day` | every 3 days, 06:00 | Batches routine upstream changes; may collide with a long MAJOR monitor run (see below) |
| `memory-consolidation` | 06:00 daily | Memory consolidation ONLY — never an update |

Both update jobs load this skill + coding-agent-discipline as authority, use continuity + attach-to-session, and deliver to origin.

## Daily monitor is fingerprint-gated, not LLM-gated
Run a deterministic script first that compares our pin to upstream `main` and emits a fingerprint (commits/files ahead, newest stable tag). Unchanged fingerprint -> emit one line and exit **without calling the model**; that is what keeps a daily cadence cheap. Only a changed fingerprint reaches the risk gate below.

## What counts as MAJOR (acts early, off-cycle)
Define it concretely so the judgement cannot drift: a new stable tag; a security/CVE, breaking change or required migration; >=300 files or >=400 commits of drift; or anything threatening a known invariant (tag-shaped pin, keyring as a core dep, latched `unknown_execution`, the operator patch ledger). Anything else waits for the next 3-day absorb run.

**`latest_stable_tag` alone under-detects: query the release list on every fingerprint change.** After the 2026-12-11/12 graft, the field stayed stuck on the September desktop tag `v2026.9.24` while upstream shipped the real core tag `v1.0.3` (2026-12-12). A monitor that only reads the field would never classify the tag as MAJOR. Check `GET /repos/NousResearch/hermes-agent/releases?per_page=6` (or `git tag --sort=-creatordate`) and compare any non-prerelease `v<major>.<minor>.<patch>` against the base in `our_pin_version` — a stable tag newer than the base is MAJOR by kind even when the fingerprint field still shows the graft artifact. Verify identity first (`git log -1 <tag>`, ancestor of `upstream/main`).

## Risk gate (operator's chosen policy)
- SMALL/safe release AND all local gates green -> auto-merge the PR, unpin Railway once (exactly one redeploy), verify /health. 3-day lane only.
- LARGE release (milestone rollup) OR any gate fails -> stage branch+PR, run gates, HOLD merge/deploy for the operator. Never auto-merge a milestone.
- MAJOR change caught by the daily monitor -> treat as LARGE: stage and hold, do not ride the 3-day auto-merge path.
- Classify size by the compare (see upstream-tag-upgrade.md), not the version label or release notes.

## Never run two absorb jobs on one worktree
The 05:00 monitor can still be preparing a MAJOR absorb when `upstream-absorb-3day` fires at 06:00 — both use `/data/work/Hermes-agent`. Verified 2026-12-13: the monitor was mid-absorb of `v1.0.3` (branch `absorb/v1.0.3`, 1,263 staged files, not yet committed) when the 06:00 job ran its fingerprint on the same checkout. Before staging anything read `git branch --show-current` and `git status --porcelain`: if an `absorb/*` branch is checked out or has staged changes, DEFER with a one-line report — the in-flight job owns that tag; re-staging on top of it mixes two jobs' work into one PR. A clean fingerprint is not proof the tree is free: the pin still points at the old tag while the release is half-applied.

## No deployment loop
Pin the Railway source to the current head BEFORE absorbing (freezes auto-deploy during the work); UNPIN once after merge so exactly one redeploy carries the change. Make merge+unpin the LAST action so the report lands before the gateway restarts. Never leave the source unpinned across multiple commits. If the source already tracks `main` (no commit pin), the PR merge IS the single deploy — do not also call a source-connect/pin-build (it builds immediately) or you double-deploy.

## Survive the update's own restart
The update turn is interrupted by its own deploy; cron turns get no auto-continuation. Do not rely on the update turn resuming. Post-update consolidation is the separate 06:00 cron; other queued follow-ups go through the boot-resume hook. Finish the report + staging before triggering the deploy.

Boot-resume queue (to run a job AFTER the redeploy, not on the old image):
- Write `/data/.hermes/pending-tasks.json` as `{"tasks":[...]}` BEFORE the restart; each task = `id`, `action` = `run-cron`, `status` = `pending`, `job` (cron name), `job_id`, `after_deploy_commit` (sha). `/data` survives the deploy, so it rides across — write it well inside the build window (~2.5 min).
- `start.sh` runs `boot_resume.py` on every boot (before `server.py`); with any pending task it schedules a one-shot dispatcher "in 2m", idempotently (skips if a boot-resume job already exists). The dispatcher reads `/health.git_sha` and runs `hermes cron run <job>` ONLY when `git_sha == after_deploy_commit`; else it leaves the task pending. Its prompt refuses `deploy`/irreversible actions unattended.
- `after_deploy_commit` must be the commit Railway actually BUILDS. With the source on `main`, a PR merge auto-triggers exactly one deploy of the **merge-commit** sha (confirm via `list_deployments`: reason `deploy`, `commitHash` == merge sha) — NOT the PR head sha. The merge API returns that sha; pin the queue to it.
- The gate is dead unless `/health` actually returns `git_sha` (see SKILL.md pitfall): confirm `git_sha` is present before trusting it.

## Fork sync before absorb
The operator fork can lag upstream and may not carry release tags. Sync it (or fetch the tag from upstream) before the core swap. Cross-fork compare needs the `owner:branch` form (`compare/main...NousResearch:main`); the plain form 404s.

## Ecosystem scout lane
Re-parse the directory feed each run (ecosystem-repo-adoption.md §6); diff vs the previous run (continuity) to surface only NEW/updated useful elements; apply fit/quality/licence/safety gates. Significant or core-modifying elements are PROPOSED and held, never auto-absorbed. Memory is one category among skills/plugins/tools/safety/surfaces.

## Cron budget
The cron watchdog is an INACTIVITY limit, default 600s (cron/scheduler.py `_cron_inactivity_seconds`, override HERMES_CRON_TIMEOUT, 0=unlimited), not a wall-clock cap. An absorb that keeps emitting tool output can run long; a silent stretch kills the turn. Keep making progress.

## Local test gate
The cron/job runner Python (`run-in-hermes-env`) has **no pytest**. Run the gate in the newest project test venv under `/data/.hermes/installs/*/test-environment/`; `railway_tests/` there is the baseline. Compare failure-NAME sets vs baseline, not just pass/fail counts — a renamed test flips the count without a real regression.
