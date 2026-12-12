#!/usr/bin/env python3
"""Rewrite the vendored-upstream pin that README.md states.

railway-source.json is the recorded pin; README.md must never restate the
upstream version or commit by hand, or the two drift apart silently. Every such
clause lives between the markers below and is rendered from the pin:

    python3 scripts/gen_readme_provenance.py           # rewrite README.md
    python3 scripts/gen_readme_provenance.py --check   # exit 1 when stale

railway_tests/test_readme_provenance.py runs the --check form, so bumping the
pin without regenerating the README fails the suite instead of shipping a stale
claim. Stdlib only: no YAML, no third-party parser.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BEGIN = "<!-- upstream-pin:begin -->"
END = "<!-- upstream-pin:end -->"
BLOCK = re.compile(re.escape(BEGIN) + r"(.*?)" + re.escape(END), re.DOTALL)
COMMIT = re.compile(r"[0-9a-f]{40}")
REQUIRED = ("repo", "ref", "version", "commit")


def load_pin(source: Path) -> dict:
    """Return railway-source.json's upstream pin, rejecting an unusable one."""
    upstream = json.loads(source.read_text(encoding="utf-8"))["upstream"]
    for key in REQUIRED:
        value = upstream.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{source}: upstream.{key} must be a non-empty string")
    if not COMMIT.fullmatch(upstream["commit"]):
        raise ValueError(
            f"{source}: upstream.commit must be a full 40-character lowercase hex "
            f"SHA, got {upstream['commit']!r}"
        )
    return upstream


def render_block(pin: dict) -> str:
    """The provenance clause shared by every place README states the pin.

    The ref is named as the ref it is (`main`) beside the full commit, so the
    claim never reads as a release tag.
    """
    return f" (`{pin['ref']}` at `{pin['commit']}`, version `{pin['version']}`)"


def render(readme: str, pin: dict) -> str:
    """Return readme with every provenance block rendered from pin.

    The markers stay in place: they are what makes the next render possible.
    """
    if not BLOCK.search(readme):
        raise ValueError(f"README has no {BEGIN} ... {END} provenance block")
    return BLOCK.sub(lambda _match: BEGIN + render_block(pin) + END, readme)


def check(readme_path: Path, source_path: Path) -> list[str]:
    """Return [] when README states the recorded pin, else the drift found."""
    current = readme_path.read_text(encoding="utf-8")
    if current == render(current, load_pin(source_path)):
        return []
    return [
        f"{readme_path}: vendored-upstream claim does not match the pin recorded "
        f"in {source_path}"
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="report drift instead of rewriting"
    )
    parser.add_argument("--readme", type=Path, default=ROOT / "README.md")
    parser.add_argument("--source", type=Path, default=ROOT / "railway-source.json")
    args = parser.parse_args(argv)

    if args.check:
        issues = check(args.readme, args.source)
        for issue in issues:
            print(issue, file=sys.stderr)
        if issues:
            print("run: python3 scripts/gen_readme_provenance.py", file=sys.stderr)
            return 1
        return 0

    current = args.readme.read_text(encoding="utf-8")
    updated = render(current, load_pin(args.source))
    if updated == current:
        print(f"{args.readme}: already states the recorded pin")
        return 0
    args.readme.write_text(updated, encoding="utf-8")
    print(f"{args.readme}: provenance re-rendered from {args.source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
