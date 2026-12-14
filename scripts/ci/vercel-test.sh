#!/usr/bin/env bash
# Root `pnpm test` → the canonical Python gate (scripts/run_tests.sh) on a
# scoped subset, so the same command works locally and as the Vercel CI turbo
# task tagged ["ci","ci:os:ubuntu"].
#
# Scope: a curated, fast, deterministic slice of the suite (not the ~9.4k-file
# full run). Override it without editing this file:
#   HERMES_CI_TEST_PATHS="tests/contracts tests/pm" pnpm test
#   bash scripts/ci/vercel-test.sh tests/agent/test_chat_completion.py
#   HERMES_CI_TEST_PATHS="tests/" pnpm test        # full suite (expensive)
# Extra args are forwarded to scripts/run_tests.sh (bare pytest flags work).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

# CI default scope: tests/contracts (repo-wide invariants: package layout,
# plugin manifests, provider contracts) + tests/approval (the approval gate).
# 271 files / ~8.7k cases, ~95 s each at -j 8 on a dev box, and none of it
# needs network, Docker, or secrets. Expansion is a one-liner: set
# HERMES_CI_TEST_PATHS="tests/contracts tests/approval tests/agent tests/tools"
# (or "tests/" for the full ~9.4k-file suite) in the turbo task env.
DEFAULT_PATHS="${HERMES_CI_TEST_PATHS:-tests/contracts tests/approval}"

if [ -z "${HERMES_PYTHON:-}" ] || ! "$HERMES_PYTHON" -c 'import pytest' 2>/dev/null; then
  if [ -x "$ROOT/.venv/bin/python" ] && "$ROOT/.venv/bin/python" -c 'import pytest' 2>/dev/null; then
    export HERMES_PYTHON="$ROOT/.venv/bin/python"
  else
    echo "vercel-ci: provisioning the repo-local Python env (bootstrap step)" >&2
    CI_SKIP_JS=1 bash "$ROOT/scripts/ci/vercel-bootstrap.sh"
    export HERMES_PYTHON="$ROOT/.venv/bin/python"
  fi
fi

# shellcheck disable=SC2086  # word splitting is intended: a list of paths
if [ "$#" -eq 0 ]; then
  set -- $DEFAULT_PATHS
fi

exec bash "$ROOT/scripts/run_tests.sh" -j "${HERMES_TEST_WORKERS:-4}" "$@"
