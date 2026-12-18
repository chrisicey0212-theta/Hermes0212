#!/usr/bin/env bash
set -e

# Refuse links before seeding directories/stamps. Config and .env are seeded
# by the preparation worker only after interrupted PM publication is recovered.
for path in /data/.hermes /data/.hermes/config.yaml /data/.hermes/.env /data/.hermes/profiles \
            /data/.hermes/.install_method /data/.hermes/auth.json; do
  if [ -L "$path" ]; then
    echo "[template-config-migrate] ERROR: refusing symlinked Hermes path: $path" >&2
    exit 1
  fi
done

# Create the directories Hermes expects before the admin server starts.
# The preparation worker seeds config only after journal recovery. Without these,
# `hermes dashboard` endpoints that hit logs/, sessions/, cron/, etc. can fail
# with opaque errors even though no auth is actually involved.
# NOTE (hermes >= v2026.7.1): several dirs were consolidated and are now
# resolved via get_hermes_dir("<new>", "<old>"), which returns the NEW path
# unless the OLD one already has *content*. Seeding an empty legacy stub no
# longer "claims" it — hermes ignores empty stubs and writes to the new path
# (upstream #27602). So we seed the NEW paths: pairing -> platforms/pairing,
# image_cache -> cache/images, audio_cache -> cache/audio. A populated legacy
# dir from a pre-v2026.7.1 deploy still wins on both sides, so no migration is
# needed. server.py:_resolve_pairing_dir() mirrors this same rule for the
# admin panel's Users tab — keep the two in sync on future bumps.
mkdir -p /data/.hermes/cron /data/.hermes/sessions /data/.hermes/logs \
         /data/.hermes/memories /data/.hermes/skills /data/.hermes/platforms/pairing \
         /data/.hermes/hooks /data/.hermes/cache/images /data/.hermes/cache/audio \
         /data/.hermes/workspace /data/.hermes/skins /data/.hermes/plans \
         /data/.hermes/home

# Seed config only when the persistent volume does not already have it.
# SOUL.md and memory are operator-owned state: seed them when absent, absorb
# repo updates only while the volume file is still byte-identical to the last
# seeded copy, and otherwise preserve the operator file with the repo version
# beside it as *.repo-proposed. Seed skills are repo-controlled playbooks,
# reapplied every boot through the manifest-aware sync, but that sync likewise
# absorbs updates only into pristine files and preserves operator edits.
if [ -d /opt/hermes-runtime-seeds ]; then
  if [ ! -f /data/.hermes/config.yaml ] && [ -f /opt/hermes-runtime-seeds/config.yaml ]; then
    cp /opt/hermes-runtime-seeds/config.yaml /data/.hermes/config.yaml
  fi
  # The seed copy above only fires for a fresh home. An existing config never
  # receives the Webapp block, so add it once here (no-op if a webapp key exists,
  # which is also how the operator's rollback survives reboots).
  /opt/hermes/wrapper-venv/bin/python -E -s /app/template_helpers/ensure_webapp_config.py \
    /data/.hermes/config.yaml
  # Operator-owned SOUL + memory: operator-precedence absorb, never clobber edits.
  /opt/hermes/wrapper-venv/bin/python -E -s /app/template_helpers/sync_operator_seeds.py \
    /opt/hermes-runtime-seeds /data/.hermes
  if [ -d /opt/hermes-runtime-seeds/scripts ]; then
    mkdir -p /data/.hermes/scripts
    for seed_script in /opt/hermes-runtime-seeds/scripts/*; do
      [ -f "$seed_script" ] || continue
      target="/data/.hermes/scripts/$(basename "$seed_script")"
      [ -e "$target" ] || cp "$seed_script" "$target"
    done
  fi
  if [ -d /opt/hermes-runtime-seeds/skills ]; then
    /opt/hermes/wrapper-venv/bin/python -E -s /app/template_helpers/sync_runtime_seed_skills.py \
      /opt/hermes-runtime-seeds/skills /data/.hermes/skills
  fi
  # Honcho memory provider ships in the plugin CATALOG, not in this image. The
  # seed no longer names it (memory.provider: hindsight), so bootstrap only
  # runs when the ACTIVE config actually still selects honcho — old volumes,
  # or a fresh volume restored from an old seed. Guarded by a SENTINEL written
  # only after a successful install: a bare directory can be a half-written
  # install and must be repaired, while a completed one is never touched again.
  # Every failure path is deliberately non-fatal — a broken boot takes the whole
  # agent offline, which is far worse than a missing memory provider.
  honcho_provider=0
  if /opt/hermes/wrapper-venv/bin/python -E -s -c 'import sys
from ruamel.yaml import YAML
c = YAML(typ="safe").load(open(sys.argv[1])) or {}
sys.exit(0 if (c.get("memory") or {}).get("provider") == "honcho" else 1)' \
       /data/.hermes/config.yaml 2>/dev/null; then
    honcho_provider=1
  fi
  if [ "$honcho_provider" = 1 ] && [ -n "${HONCHO_API_KEY:-}" ]; then
    if [ ! -f /data/.hermes/plugins/.honcho-seeded ]; then
      mkdir -p /data/.hermes/plugins /data/.hermes/logs || true
      # -k: without a kill-after, a child that ignores SIGTERM keeps `timeout`
      # waiting indefinitely, so 240 alone is not a real bound.
      if timeout -k 10 240 /opt/hermes/bin/hermes plugins install honcho --enable --yes-deps \
           >>/data/.hermes/logs/plugin-seed.log 2>&1; then
        : > /data/.hermes/plugins/.honcho-seeded 2>/dev/null || true
      else
        echo "[start.sh] honcho plugin install failed or timed out (non-fatal; retried next boot)" >&2 || true
      fi
    fi
  elif [ "$honcho_provider" = 1 ]; then
    echo "[start.sh] HONCHO_API_KEY unset: config names honcho but the plugin cannot authenticate; memory falls back" >&2 || true
  fi
  # Plugin 1.3.0 hardcodes a 600-char (~150 token) injection cap, and the knob
  # documented for it (`dialecticMaxChars`) sits in host_config.DEAD_KEYS, so it
  # is stripped and cannot be used. Honcho's own docs size context in tokens —
  # context(tokens=1500) for small models, 2000-3000 for larger — so restore the
  # documented floor. Idempotent (rewrites only when it differs, keeps a .bak)
  # and never fatal: a missing or reshaped plugin just skips.
  if [ "$honcho_provider" = 1 ] && [ -f /app/template_helpers/patch_honcho_injection.py ]; then
    /opt/hermes/wrapper-venv/bin/python -E -s /app/template_helpers/patch_honcho_injection.py \
      --chars 6000 >>/data/.hermes/logs/plugin-seed.log 2>&1 || true
  fi
fi

# Stamp the install method as "docker" so hermes treats this as an immutable
# container image, not a pip checkout. detect_install_method() reads the
# code-scoped /opt/hermes-agent/.install_method baked by Dockerfile first, then
# this home-scoped stamp when running in a container, before .git / pip fallback.
# Those stamps make the dashboard's "Update Hermes" button refuse an ephemeral
# in-container pip upgrade, which could desync the Python package from this
# image's pre-built web_dist/ui-tui bundles. The real upgrade path is to bump
# HERMES_REF and redeploy. Rewrite this home stamp each boot to self-heal it.
printf 'docker\n' > /data/.hermes/.install_method

# PM now owns optional dependencies. Keep any legacy lazy-packages directory
# intact for rollback, but never load its Python 3.12 extensions into 3.14.
unset HERMES_LAZY_INSTALL_TARGET

# server.py binds /setup and /health before running template_helpers/prepare_hermes.py under a
# bounded, visible supervisor. That worker settles interrupted PM publication,
# refreshes the current image's dependencies and migrates root/named configs
# before either Hermes child can start.

# Bootstrap OAuth tokens from env var (e.g. xAI Grok SuperGrok).
# Set HERMES_AUTH_JSON_BOOTSTRAP to the contents of a locally-generated
# ~/.hermes/auth.json. Written only once — subsequent token refreshes update
# the file in place on the persistent volume.
# Created under umask 077 so the tokens are never briefly world-readable
# between the write and the chmod.
if [ ! -f /data/.hermes/auth.json ] && [ -n "${HERMES_AUTH_JSON_BOOTSTRAP}" ]; then
  (umask 077 && printf '%s' "${HERMES_AUTH_JSON_BOOTSTRAP}" > /data/.hermes/auth.json)
  chmod 600 /data/.hermes/auth.json
fi

# Clear stale gateway runtime files left over from the previous container.
# hermes writes these on start but does not remove them on SIGTERM, and /data
# is a persistent volume, so they survive into the next boot:
#   gateway.pid   -> "PID file race lost to another gateway instance"
#   gateway.lock  -> since v2026.8.27 get_running_pid() also consults the lock,
#                    and the new cross-profile gate makes `--replace` REFUSE a
#                    pid it cannot prove owns this HERMES_HOME (gateway/run.py
#                    "Refusing --replace"), which no retry can clear
#   gateway.sock  -> a stale control socket blocks the fresh bind; since
#                    v0.23.4 a failed control-socket bind is FATAL at gateway
#                    startup, so this sweep is load-bearing
#   processes.json and each named profile's gateway.pid/processes.json ->
#                    v0.23.4's own container boot (hermes_cli/container_boot.py
#                    _STALE_RUNTIME_FILES) clears these per profile: an equal
#                    PID in a new container is a different process
# No hermes process can be running here (we are pre-exec in a fresh
# container), so removing them unconditionally is safe.
rm -f /data/.hermes/gateway.pid /data/.hermes/gateway.lock /data/.hermes/gateway.sock \
      /data/.hermes/processes.json
for profile in /data/.hermes/profiles/*/; do
  [ -d "$profile" ] && [ ! -L "${profile%/}" ] || continue
  rm -f "${profile}gateway.pid" "${profile}processes.json"
done


# HERMES_DASHBOARD_PUBLIC_URL is deliberately NOT exported here. server.py owns
# it: build_hermes_env() sets it only alongside the basic-auth credentials that
# satisfy hermes' auth gate. Declaring the URL without them makes the dashboard
# SystemExit at startup (v2026.8.27's should_require_dashboard_auth), and since
# Dashboard has no respawn supervisor every proxied page 503s until redeploy
# while /setup and /health stay green. Setting it here would skip that pairing.

# Railway meters page cache as memory usage, so idle file pages cost real money
# long after anything read them. Drop the cache of INACTIVE files on a loop:
# nothing is deleted or moved, posix_fadvise(POSIX_FADV_DONTNEED) only releases
# the kernel's copy. Two guards keep the working set hot — files mapped by a
# live process are skipped, and files modified in the last 15 minutes are left
# alone. Measured on the live volume: 2.39 GB reclaimed in 9 s.
# The guard adapts to the host (--mode auto): on a metered host (Railway runtime
# markers in env) it evicts every pass; on a flat-rate host (the OVH VPS
# container) RAM is not billed and page cache is free working memory, so it only
# evicts when the cgroup is at/over PAGE_CACHE_GUARD_PRESSURE_PCT of its limit.
# Set PAGE_CACHE_GUARD=0 to disable without rebuilding the image.
if [ "${PAGE_CACHE_GUARD:-1}" = "1" ] && [ -f /app/template_helpers/page_cache_guard.py ]; then
  nohup /opt/hermes/wrapper-venv/bin/python -E -s /app/template_helpers/page_cache_guard.py \
    --loop --interval 3600 --min-mb 1 --skip-recent-minutes 15 \
    --mode "${PAGE_CACHE_GUARD_MODE:-auto}" \
    --pressure-pct "${PAGE_CACHE_GUARD_PRESSURE_PCT:-80}" \
    >>/data/.hermes/logs/page-cache-guard.log 2>&1 &
fi

# Boot-resume hook: if the persistent pending-tasks queue holds unfinished work
# (e.g. a consolidation queued behind an update redeploy), schedule a one-shot
# agent task to resume it once the gateway's cron scheduler is up. Dispatch only;
# guarded so it can never block or fail the boot.
/opt/hermes/wrapper-venv/bin/python -E -s /app/template_helpers/boot_resume.py || true

exec /opt/hermes/wrapper-venv/bin/python -E -s /app/server.py
