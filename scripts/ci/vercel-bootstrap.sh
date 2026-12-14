#!/usr/bin/env bash
# Vercel CI bootstrap.
#
# Vercel CI runs this as `ci.bootstrapping.installCommand` (vercel.json) on its
# Amazon Linux bootstrap image, then mounts the checkout into the task image
# declared by the turbo task tags (`ci:os:ubuntu`). Anything the task needs
# must therefore be installed INTO the repo dir — hence `.ci/` and `.venv`.
#
# Nothing here needs a secret: the Python test gate (scripts/run_tests.sh)
# blanks env vars, and installEnv is `{}` so no dashboard env leaks in.
#
# Idempotent: the task script re-runs it when the repo-local venv is missing or
# broken, so a bootstrap/task image mismatch can never strand a run.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

# ── JS side (optional) ──────────────────────────────────────────────────────
# The Python gate does not need node_modules; this only puts Turborepo (used by
# Vercel CI/`turbo run`) in the repo for local parity. Skipped when CI_SKIP_JS=1
# (set by the task script when it has to provision Python itself).
if [ "${CI_SKIP_JS:-0}" != "1" ] && command -v node >/dev/null 2>&1; then
  if ! command -v pnpm >/dev/null 2>&1 && command -v corepack >/dev/null 2>&1; then
    # pnpm is pinned by pm/lock.json; the root preinstall hook refuses npm.
    corepack enable >/dev/null 2>&1 || true
    corepack prepare pnpm@12.15.0 --activate >/dev/null 2>&1 || true
  fi
  if command -v pnpm >/dev/null 2>&1; then
    # Root importer only: that is where turbo lives. Workspace installs
    # (electron, desktop) are large and irrelevant to the Python gate.
    pnpm install --filter . --frozen-lockfile --ignore-scripts \
      || echo "vercel-ci: root pnpm install failed; continuing (Python gate does not use node_modules)" >&2
  else
    echo "vercel-ci: no pnpm on the bootstrap image; skipping JS install" >&2
  fi
fi

# ── Python side (required) ──────────────────────────────────────────────────
# uv provisions a managed CPython 3.14 (pyproject requires >=3.14) and syncs
# the exact locked dependency set. Both the interpreter and the uv cache live
# inside the repo so they survive into the task image.
export UV_PYTHON_INSTALL_DIR="${UV_PYTHON_INSTALL_DIR:-$ROOT/.ci/python}"
export UV_CACHE_DIR="${UV_CACHE_DIR:-$ROOT/.ci/uv-cache}"

UV=""
if command -v uv >/dev/null 2>&1; then
  UV="$(command -v uv)"
elif [ -x "$ROOT/.ci/bin/uv" ]; then
  UV="$ROOT/.ci/bin/uv"
else
  mkdir -p "$ROOT/.ci/bin"
  curl -LsSf https://astral.sh/uv/0.13.14/install.sh | env UV_INSTALL_DIR="$ROOT/.ci/bin" sh
  UV="$ROOT/.ci/bin/uv"
fi

"$UV" python install 3.14
# --frozen: the lockfile is authoritative in CI, never re-resolved.
# dev group: pytest, pytest-asyncio, hypothesis, ... (default-groups = [] in
# [tool.uv], so the groups must be named explicitly).
# test group: distlib/anthropic, needed by parts of the suite.
# The venv keeps absolute paths; if the task image mounts the copy elsewhere,
# scripts/ci/vercel-test.sh detects the broken interpreter (import pytest) and
# re-runs this script inside the task, so a path change costs time, not a run.
"$UV" sync --frozen --python 3.14 --group dev --group test

"$ROOT/.venv/bin/python" - <<'PY'
import sys
import pytest

print(f"vercel-ci: python {sys.version.split()[0]} ({sys.executable}), pytest {pytest.__version__}")
PY
