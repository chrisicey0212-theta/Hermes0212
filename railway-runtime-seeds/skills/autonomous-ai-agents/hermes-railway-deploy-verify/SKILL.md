---
name: hermes-railway-deploy-verify
description: Use when vetting a Hermes Railway image build before deploy.
version: 1
author: hermes
license: proprietary
platforms: [linux]
metadata:
  hermes:
    tags: [railway, deploy, verify, hermes]
    related_skills: [coding-agent-discipline, hermes-agent]
---

# Hermes Railway controlled-source deploy verification

Vet a Hermes Railway controlled-source image PR before merging or deploying, so the vendored core stays byte-identical to upstream and the live volume is never clobbered.

## When to Use
Before merging or deploying any change to the Hermes Railway build (Dockerfile, start.sh, server.py, railway-source.json, or the vendored core), or before deploying a new Hermes image to Railway, so the live /data volume, routing, and admin credential survive intact.

## Procedure
1. Confirm the provenance pin. Read `railway-source.json` and the Dockerfile `ARG HERMES_REF`; the build must fail if the pin ref != `HERMES_REF` or the commit is not 40-hex (`build_hermes_image.py` enforces this). Mismatch = do not deploy.
2. Prove the vendored core is byte-identical to the live upstream checkout. Compare top-level git object SHAs (tree/blob) between the PR head and the live Hermes ref. Matching tree SHAs = identical subtrees; any mismatch in core subtrees (`agent/`, `gateway/`, `hermes_cli/`, `pm/`, `persistence/`, `plugins/`, `providers/`, `web/`, `ui-tui/`, `skills/`) is a fork, not a vendor.
3. Confirm seeding is first-boot-only. `start.sh` must seed `config.yaml`, `SOUL.md`, scripts under `[ ! -f … ]` / `[ -e … ] ||` guards so a redeploy never overwrites the live volume. SOUL.md and memories/ are operator-owned: absent → seeded once; present → never clobbered by redeploy. Repo-controlled seed skills are re-synced every boot via the manifest-aware helper.
4. Confirm operator-precedence absorb for SOUL/memory. When the repo carries an updated SOUL.md or memory file, boot must absorb it only when the volume file is byte-identical to the last-seeded digest (pristine); any operator edit must be preserved, with the repo version surfaced as `<stem>.repo-proposed<suffix>`. Verify `start.sh` calls the operator-seed sync helper and a digest manifest records seeded bytes, never operator bytes.
5. Compare the config seed against live `/data/.hermes/config.yaml`. Routing/model divergence (e.g. `fallback_providers`, `moa`) is inert on the current volume but wrong for fresh-volume recovery — re-export the seed from live config before relying on it.
6. Confirm the admin credential. The admin server (`server.py`) requires `ADMIN_PASSWORD` as a Railway service variable and refuses to boot without it; it must never be logged. Set it before deploying.
7. Confirm seeds contain no secret-shaped values (0 hits).
8. Confirm CI is validation-only (unit tests + lint + `docker build --check`), not a real image build; a real build should catch load-bearing drift.
See `references/operator-precedence-seed-pattern.md` for the digest-manifest absorb-or-preserve pattern used by the operator-seed sync helper.
See `references/soul-memory-architecture.md` for what SOUL vs memory vs skills ARE (identity vs facts vs procedures), the personality>memory priority, and why core personality must stay inline in always-on SOUL rather than routed to a sub-file.

## Runtime memory & cost (Railway)
Railway bills RAM **usage-based** ($10/GB-month) for memory *held*, and `MEMORY_USAGE_GB` tracks the cgroup total **including page cache** — not just process RSS. Linux filling spare RAM with file cache therefore inflates the bill directly.
- Never tell the user page cache is free on Railway. Verify with `get_service_metrics` (`MEMORY_USAGE_GB` vs `MEMORY_LIMIT_GB`) and compare the metered figure to `/sys/fs/cgroup/memory.stat` (`anon` = real process memory, `file` = cache). A metered ~5 GB against ~1.1 GB of anon means ~3 GB of the bill is page cache.
- The cgroup `memory.max` (e.g. 24 GB) is the Pro per-replica **ceiling**, not a provisioned tier you pay for; billing is per-minute usage, so lowering headroom saves nothing — cutting *held* memory does.
- Global cache-eviction levers are blocked in-container: `/proc/sys/vm/drop_caches` and cgroup `memory.high`/`memory.max` are not writable from the agent shell (check with `test -w`, do not assume). BUT **per-file eviction works without root**: `posix_fadvise64(fd, 0, 0, POSIX_FADV_DONTNEED=4)` on a file fd drops its *unmapped* page cache while keeping the file on disk (verified freeing ~1.6 GB). First confirm no live process maps the file (`grep <lib> /proc/*/maps`); it only evicts unreferenced pages, and they return on next import. Use it for stale-but-needed lib cache; use deletion for dead residue.
- Two complementary levers: (a) **delete** regenerable dead residue for good (rustup/puccinialin toolchain, pip/uv download caches) — frees disk + cache permanently; (b) **fadvise-evict** stale but still-needed files (data libs) — frees RAM now, returns on use. The session DB / active working set re-caches on use — accept a floor.
- Volume storage is $0.15/GB-month vs RAM $10/GB-month: keep dormant data on the volume, never resident.
- Data-analysis libs (pandas/polars/pyarrow/duckdb) are **core deps installed into the LIVE runtime venv** (`/data/.hermes/installs/<hash>/environments/<hash>/venv/lib/python3.14/site-packages`), NOT the image python (`/opt/hermes/tools/...` has none of them); the gateway maps this venv. **numpy IS imported at runtime** (`plugins/memory/__init__.py`, `plugins/platforms/discord/voice_mixer.py`) — never remove numpy. pandas/polars/pyarrow/duckdb have zero runtime imports (only `build_hermes_image.py`), so they can be surgically deleted once local data-analysis/live reads are abandoned — but they are declared core deps, so the boot closure-repair / next deploy reinstalls them; permanent removal needs a PR to the Hermes-agent dependency manifest. Verify removal with `importlib.util.find_spec` (no import, avoids re-caching) and confirm gateway + core modules still load.
- To find what actually occupies the cache (`vmtouch`/`pcstat`/`fincore` are usually absent), run `scripts/page-cache-scan.py` — a `mincore()` scan that dedupes by `(st_dev, st_ino)` so uv hardlinks don't double-count, reporting resident bytes by category.

## Source switch & template choice — what survives vs what is replaced
Pointing Railway at a different source (template/upstream instead of the fork, or vice versa) rebuilds the **image** but reuses the **volume**. When the user asks "will I lose everything / will the extra .py be gone", answer by layer:
- **Volume layer (`/data`, attached to the service, reused on any source switch) → SURVIVES:** SOUL.md, memories (MEMORY.md/USER.md), config.yaml, .env, state.db (sessions/history/cron/pairing), operator skills, `/data/.hermes/scripts/*.py`, every skill's `scripts/*.py`, and workspace code under `/data/work/`. This is guaranteed by seed-if-absent (`[ ! -f ]` / `[ -e … ] ||`) and operator-precedence (edited SOUL/memory preserved, repo version surfaced as `*.repo-proposed`; repo seed skills only update pristine files).
- **Image layer (rebuilt from whatever source you point at) → REPLACED:** `/app/server.py` + `/app/template_helpers/*.py` (build_hermes_image, sync_operator_seeds, sync_runtime_seed_skills, prepare_hermes, migrate_hermes_configs, pre_upgrade_backup, check_pending_deliveries) and `/opt/hermes/repo/*.py` (~3.6k vendored official-core files). The template's own wrapper and the official core come back with the template; only **fork-specific image `.py` beyond the template's tree** is lost. "Extra .py" on `/data` survives; only fork-only image code is replaced.
- **The one safety rule:** switch the source on the **existing service** and **keep the volume**. Creating a new service or deleting the volume is the only way to lose the brain — repo→template does not.
- Template defaults (e.g. OpenRouter) only affect a **fresh** volume; an existing volume's `config.yaml` carries the user's provider, so a switch never silently re-points the model.
- **Never point the service at the upstream repo directly.** The official upstream image has no Railway layer: no `railway.toml`, no admin-wrapper `server.py`, no `start.sh` seeding, no `ADMIN_PASSWORD` gate. A direct build has no start command, no dashboard and no volume seeding — deploy from the operator's own repo, which carries the wrapper and vendors the pinned upstream core (`railway-source.json`: upstream repo + ref + 40-hex commit, mirrored by `ARG HERMES_REF`).
- **A GitHub fork of a public repo cannot be made private.** For a private deploy repo of a public upstream, use an independent private copy with the pin/upstream remote as the sync source, not a fork. Absorb each upstream release as a reviewed branch+PR: bump the pin, verify the vendored core is byte-identical to the new ref, CI green, then Railway rebuilds. See `references/upstream-tag-upgrade.md` for the full absorb procedure (release-note triage → core swap → wrapper-pin re-grep → local test gate → deploy → live verify).
See `references/post-deploy-live-verification.md` for the post-deploy functional battery: cookie-login probing (Secure-cookie-over-http trap), real v1.0.0 admin API routes, three-way core divergence diff, seed-sync log proof, and tool-path smoke tests. Elements worth taking from other derivatives are cherry-picked into the operator layer the same way — never by switching the service source.
See `references/railway-template-landscape.md` for the marketplace-code → repo mapping, per-template recommendation, and the `/opt/data`-mount gotcha.
See `references/ecosystem-repo-adoption.md` for vetting external/companion repos (activity cadence, licence, agent-adapter support) before absorbing anything into our deployment.

## Pitfalls
- Do not trust a PR description claiming provenance match; verify `railway-source.json` ref/commit against `HERMES_REF` and the live checkout SHA. The pin is content-addressed only if checked.
- Seed config drift is harmless until the volume is wiped, then it resurrects banned providers (openrouter/openai-codex/claude-opus-5.5). Treat seed drift as a deploy blocker for fresh-volume recovery.
- `docker build --check` in CI does not build the image; drift can pass CI. Require a real build for load-bearing changes.
- `ADMIN_PASSWORD` absence kills the whole container (Telegram gateway included). Set it as a service variable, not an auto-generated value.
- Operator edits to seed-managed skill files were clobbered on redeploy: the retirement path preserved them, but the copy path in `sync_seed_skill()` overwrote any file whose bytes differed from the new seed with no operator-edit guard. PR #22 adds the guard (absent or pristine-per-previous-manifest → absorb; operator-edited → preserve, listed in `preserved`). After deploy, confirm `preserved=` in the boot sync log for any operator-edited skill.
- SOUL/memory survive redeploy, but seed-if-absent alone means a repo SOUL improvement cannot reach an existing volume. PR #22 wires operator-precedence absorb via `sync_operator_seeds.py`. An existing operator SOUL is legacy-unrecorded, so it stays preserve-mode: repo updates surface as `SOUL.repo-proposed.md` for manual absorb rather than auto-applying. This is intended (operator chooses to absorb), not a defect.
- Do not equate "reclaimable" with "free" on a usage-billed PaaS: Railway meters held memory including page cache, so reclaimable cache is still billed until evicted. Quote the metered `MEMORY_USAGE_GB`, never the anon RSS, when discussing cost. The only durable in-container lever is pruning stale on-volume residue — don't promise `drop_caches`/cgroup-limit tweaks that are non-writable here.
- An upstream bump renames core modules the wrapper pins import and can remove platform extras — a stale import passes the image build and fails at container boot (gateway crash-loop). Before merging a bump, grep the wrapper and template_helpers for every import the release's Upgrade notes mark as moved (e.g. terminal tooling → `terminal_backends.local`, memory-provider selection → `memory_provider_migration`, a platform extra dropped from `pm/extras.py`), and boot the gateway locally against a scratch profile.
