#!/usr/bin/env bash
# Re-mirror this skill from the source repo (chrisicey0212-theta/LLM-agent).
# Usage: bash sync-from-repo.sh [--check]
#   --check  only report drift, change nothing
set -euo pipefail

REPO=/data/work/LLM-agent
SRC="$REPO/.agents/skills/parallel-general-research"
DST="$(cd "$(dirname "$0")/.." && pwd)"

if [ ! -d "$REPO/.git" ]; then
  echo "repo missing; cloning" >&2
  gh repo clone chrisicey0212-theta/LLM-agent "$REPO" -- --quiet
fi
git -C "$REPO" fetch --quiet origin
BRANCH=$(git -C "$REPO" rev-parse --abbrev-ref HEAD)
git -C "$REPO" pull --ff-only --quiet origin "$BRANCH"

if [ "${1:-}" = "--check" ]; then
  diff -ru --exclude=SKILL.md "$SRC/references" "$DST/references" && echo "references in sync" || true
  exit 0
fi

mkdir -p "$DST/references"
cp "$SRC"/references/*.md "$DST/references/"
# SKILL.md is intentionally patched locally (frontmatter + runtime adaptation),
# so only refresh it when the repo copy changes structurally.
HEAD=$(git -C "$REPO" rev-parse --short HEAD)
echo "references mirrored from $HEAD"
