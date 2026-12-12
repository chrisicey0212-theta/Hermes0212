#!/usr/bin/env python3
"""Render the vendored-upstream pin that README.md states.

railway-source.json is the recorded pin. Everything between an
``upstream-pin:begin`` / ``upstream-pin:end`` marker pair is rendered from it,
and ``--check`` exits 1 when a rendered block has drifted from the pin.

The guarantee is deliberately bounded. ``--check`` compares only the text
inside the marker blocks: a stale claim there fails, and nothing else is
policed. Prose outside the markers is ordinary README text, so a hand-written
version name there would pass -- keep every pin claim inside a block.
railway_tests/test_readme_provenance.py adds the complementary whole-file
check that no 40-hex SHA other than the recorded ones appears anywhere; it
does not hunt for version strings, because README legitimately names
historical releases such as v2026.9.24 and flagging those would be a false
positive.

Marker integrity is validated before anything is written or advised. A README
whose begin/end markers do not pair up one-for-one into the expected number of
blocks is refused with exit 2 instead of being rewritten: the block regex is
unanchored, so on a damaged file it would silently drop everything it could
not pair. The same exit 2 covers a pin that cannot be rendered (missing or
malformed fields, a commit that is not a full 40-hex SHA, a tag-shaped ref).

    python3 scripts/gen_readme_provenance.py           # rewrite README.md
    python3 scripts/gen_readme_provenance.py --check   # exit 1 when stale,
                                                      # exit 2 when unusable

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
# A ref that starts with "v" and a digit is read as a release tag by the build:
# template_helpers/build_hermes_image.py maps a tag-shaped HERMES_REF to an
# expected SQLite version and asserts base_version against it. This deployment
# pins a branch plus a 40-hex commit, so such a ref is refused here.
TAG_SHAPED_REF = re.compile(r"v\d")
EXPECTED_BLOCKS = 2
EXIT_INVALID = 2
ADVICE = "run: python3 scripts/gen_readme_provenance.py"
REQUIRED = ("repo", "ref", "version", "commit")


class ProvenanceError(ValueError):
    """A pin or README the generator refuses to render (reported as exit 2)."""


def load_pin(source: Path) -> dict:
    """Return railway-source.json's upstream pin, rejecting an unusable one."""
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ProvenanceError(
            f"{source}: cannot read the provenance pin: {exc}"
        ) from None
    upstream = data.get("upstream") if isinstance(data, dict) else None
    if not isinstance(upstream, dict):
        raise ProvenanceError(
            f'{source}: expected an "upstream" object recording the pin'
        )
    for key in REQUIRED:
        value = upstream.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ProvenanceError(
                f"{source}: upstream.{key} must be a non-empty string"
            )
    if not COMMIT.fullmatch(upstream["commit"]):
        raise ProvenanceError(
            f"{source}: upstream.commit must be a full 40-character lowercase hex "
            f"SHA, got {upstream['commit']!r}"
        )
    if TAG_SHAPED_REF.match(upstream["ref"]):
        raise ProvenanceError(
            f"{source}: upstream.ref must be a branch name, got tag-shaped "
            f"{upstream['ref']!r}; a tag-shaped ref activates the upstream release "
            "assertions (expected_sqlite, base_version) that break this fork. "
            "Record the branch plus the full 40-hex commit instead."
        )
    return upstream


def marker_problem(readme: str) -> str | None:
    """Describe how README's provenance markers fail to pair up, else None.

    Counts, not positions, decide: an orphan begin marker still matches the
    non-greedy block regex (it runs on to the next end marker), so counting
    only the blocks would accept a file the rewrite would then mangle.
    """
    begins = readme.count(BEGIN)
    ends = readme.count(END)
    blocks = BLOCK.findall(readme)
    if begins != ends:
        return f"{begins} {BEGIN} marker(s) but {ends} {END} marker(s)"
    if len(blocks) != EXPECTED_BLOCKS:
        return f"{len(blocks)} paired provenance block(s), expected {EXPECTED_BLOCKS}"
    if any(BEGIN in body or END in body for body in blocks):
        return "provenance markers are nested rather than paired"
    leftover = BLOCK.sub("", readme)
    if BEGIN in leftover or END in leftover:
        return "stray provenance marker outside the paired blocks"
    return None


def verify_markers(readme: str, readme_path: Path | None = None) -> None:
    """Raise ProvenanceError unless README's markers pair up as expected."""
    problem = marker_problem(readme)
    if problem is None:
        return
    where = f"{readme_path}: " if readme_path is not None else ""
    raise ProvenanceError(
        f"{where}damaged upstream-pin markers: {problem}; expected "
        f"{EXPECTED_BLOCKS} paired {BEGIN} ... {END} blocks. Repair the markers by "
        "hand -- the generator will not rewrite this file."
    )


def render_block(pin: dict) -> str:
    """The provenance clause shared by every place README states the pin.

    The ref is named as the ref it is (`main`) beside the full commit, so the
    claim never reads as a release tag.
    """
    return f" (`{pin['ref']}` at `{pin['commit']}`, version `{pin['version']}`)"


def render(readme: str, pin: dict, readme_path: Path | None = None) -> str:
    """Return readme with every provenance block rendered from pin.

    The markers stay in place: they are what makes the next render possible.
    A file whose markers are damaged is refused rather than rewritten.
    """
    verify_markers(readme, readme_path)
    return BLOCK.sub(lambda _match: BEGIN + render_block(pin) + END, readme)


def drift_message(readme_path: Path, source_path: Path) -> str:
    return (
        f"{readme_path}: vendored-upstream claim does not match the pin recorded "
        f"in {source_path}"
    )


def render_from(readme_path: Path, source_path: Path) -> tuple[str, str]:
    """(current, rendered) for readme_path rendered from source_path's pin."""
    current = readme_path.read_text(encoding="utf-8")
    return current, render(current, load_pin(source_path), readme_path)


def check(readme_path: Path, source_path: Path) -> list[str]:
    """Return [] when README states the recorded pin, else the drift found.

    Raises ProvenanceError when the pin is unusable or the markers are damaged:
    both mean the claim cannot be rendered, which is not drift.
    """
    current, rendered = render_from(readme_path, source_path)
    return [] if current == rendered else [drift_message(readme_path, source_path)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check", action="store_true", help="report drift instead of rewriting"
    )
    parser.add_argument("--readme", type=Path, default=ROOT / "README.md")
    parser.add_argument("--source", type=Path, default=ROOT / "railway-source.json")
    args = parser.parse_args(argv)

    # One validation point for both modes: nothing is written and no repair
    # advice is printed until the pin and the markers are known good.
    try:
        current, updated = render_from(args.readme, args.source)
    except (ProvenanceError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INVALID

    if args.check:
        if updated == current:
            return 0
        print(drift_message(args.readme, args.source), file=sys.stderr)
        print(ADVICE, file=sys.stderr)
        return 1

    if updated == current:
        print(f"{args.readme}: already states the recorded pin")
        return 0
    args.readme.write_text(updated, encoding="utf-8")
    print(f"{args.readme}: provenance re-rendered from {args.source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
