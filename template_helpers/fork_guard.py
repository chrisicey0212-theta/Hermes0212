#!/usr/bin/env python3
"""Fork guard: warn when a change touches something that exists only because
this repo is a Railway deployment fork.

The problem it solves: this repo is *not* a 100% copy of upstream. It carries
boot hooks in start.sh, seeded skills on the volume, fork-only helpers, and a
fixed upstream pin. A routine "absorb upstream" merge can silently delete or
overwrite any of that -- which is exactly how a working deployment gets erased.

Usage:
    python3 template_helpers/fork_guard.py                    # main...HEAD
    python3 template_helpers/fork_guard.py --base newhome/main --head absorb/v1.0.3
    python3 template_helpers/fork_guard.py --ack "reason"      # proceed anyway
    python3 template_helpers/fork_guard.py --list              # show the manifest

Exit codes: 0 = nothing protected touched, 2 = protected paths touched,
1 = usage/git error. --ack only changes the exit code, never the report: the
warning is the product.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "fork-guard.json"

# Extra rules that are not worth listing as globs: any deletion under these
# trees is suspicious by construction, because upstream does not own them.
DELETE_WATCH = (
    "skills/",
    "template_helpers/",
    "railway-runtime-seeds/",
    "railway_tests/",
    ".github/workflows/",
)


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=REPO, check=True, capture_output=True, text=True
    ).stdout


def load_manifest() -> dict:
    if not MANIFEST.exists():
        return {"protect": []}
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def changed_paths(base: str, head: str) -> list[tuple[str, str, str]]:
    """Return (status, path, old_path) for every change between base and head."""
    raw = git("diff", "--name-status", "-M", f"{base}...{head}")
    out: list[tuple[str, str, str]] = []
    for line in raw.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        status = parts[0]
        if status.startswith("R") and len(parts) >= 3:
            out.append((status, parts[2], parts[1]))
        elif len(parts) >= 2:
            out.append((status, parts[1], ""))
    return out


def classify(status: str, path: str, protect: list[dict]) -> tuple[str, str] | None:
    """Return (severity, why) when the path is protected, else None."""
    for rule in protect:
        if fnmatch.fnmatch(path, rule["glob"]):
            return rule.get("severity", "warn"), rule.get("why", "fork-specific path")
    if status.startswith("D"):
        for tree in DELETE_WATCH:
            if path.startswith(tree):
                return "critical", f"deletion under {tree} -- upstream does not own this tree"
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Warn when a change touches fork-only paths.")
    ap.add_argument("--base", default="newhome/main")
    ap.add_argument("--head", default="HEAD")
    ap.add_argument("--ack", default="", help="reason to proceed despite the warning")
    ap.add_argument("--list", action="store_true", help="print the protection manifest")
    args = ap.parse_args()

    manifest = load_manifest()
    protect = manifest.get("protect", [])

    if args.list:
        for rule in protect:
            print(f"{rule.get('severity', 'warn'):8} {rule['glob']:34} {rule.get('why', '')}")
        return 0

    try:
        changes = changed_paths(args.base, args.head)
    except subprocess.CalledProcessError as exc:
        print(f"error: git diff failed: {exc.stderr.strip()}", file=sys.stderr)
        return 1

    hits: list[tuple[str, str, str, str]] = []
    for status, path, old in changes:
        verdict = classify(status, path, protect)
        if verdict:
            hits.append((verdict[0], status, path, verdict[1]))
        if old:
            verdict = classify(status, old, protect)
            if verdict:
                hits.append((verdict[0], status, old, verdict[1] + " (renamed away)"))

    if not hits:
        print(f"fork-guard: clean -- {len(changes)} path(s) changed, none fork-specific")
        return 0

    order = {"critical": 0, "core": 0, "high": 1, "warn": 2}
    hits.sort(key=lambda h: (order.get(h[0], 9), h[2]))

    print("=" * 72)
    print("FORK GUARD -- this change touches paths that are NOT upstream Hermes.")
    print(f"range: {args.base}...{args.head}   changed paths: {len(changes)}")
    print("=" * 72)
    for severity, status, path, why in hits:
        flag = "DELETE" if status.startswith("D") else status
        print(f"[{severity.upper():8}] {flag:8} {path}")
        print(f"           why: {why}")
    print("-" * 72)
    print("Merging an upstream absorb over these paths can erase the Railway")
    print("deployment behaviour they provide. Reconcile by hand: keep the fork")
    print("version, or confirm upstream replaced it with an equivalent.")
    if args.ack:
        print(f"ACKNOWLEDGED: {args.ack}")
        print("=" * 72)
        return 0
    print("To proceed deliberately: re-run with --ack \"<reason>\".")
    print("=" * 72)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
