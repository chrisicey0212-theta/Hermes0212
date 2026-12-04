#!/usr/bin/env python3
"""Export the live Hermes config as the Railway fresh-volume runtime seed.

Usage:
    python scripts/export_runtime_seed.py /path/to/live/config.yaml

The Railway seed is intentionally the complete non-secret live config, not a
curated subset: a fresh volume must reproduce routing, platform, MCP, cron,
and gateway behavior without rediscovering operator-tuned settings.  Copying
the validated YAML byte-for-byte also avoids round-trip formatting drift in
this heavily commented file.

The exporter refuses inputs that are not a YAML mapping, contain active
references to providers banned in this deployment, or contain secret-shaped
literal values.  Environment-variable references such as ``${NAME}`` are not
secrets and are preserved.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "railway-runtime-seeds" / "config.yaml"

BANNED_ACTIVE_STRINGS = (
    "openrouter",
    "openai-codex",
    "claude-opus-5.5",
    "qwen3.8-flash",
)

SECRET_SHAPED = re.compile(
    r"(sk-[A-Za-z0-9_\.-]{8,}|fc-[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,}|"
    r"ak_live_[A-Za-z0-9_\-]{8,}|keen_[A-Za-z0-9]{8,}|eyJ[A-Za-z0-9_\-.]{20,}|"
    r"\b\d{8,11}:[A-Za-z0-9_\-]{20,})"
)


def _active_strings(value: Any) -> Iterator[str]:
    """Yield keys and scalar strings represented in the active YAML document."""
    if isinstance(value, dict):
        for key, child in value.items():
            yield str(key)
            yield from _active_strings(child)
    elif isinstance(value, list):
        for child in value:
            yield from _active_strings(child)
    elif isinstance(value, str):
        yield value


def export_seed(source: Path, destination: Path = DESTINATION) -> None:
    if not source.is_file() or source.is_symlink():
        raise ValueError(f"live config is not a regular file: {source}")

    raw = source.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("live config is not valid UTF-8") from exc

    try:
        parsed = YAML(typ="safe").load(text)
    except Exception as exc:
        raise ValueError(f"live config is invalid YAML: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValueError("live config must contain a top-level YAML mapping")

    active_text = "\n".join(_active_strings(parsed)).lower()
    banned = [item for item in BANNED_ACTIVE_STRINGS if item in active_text]
    if banned:
        raise ValueError("live config still references banned provider strings: " + ", ".join(banned))

    if SECRET_SHAPED.search(text):
        raise ValueError("live config contains a secret-shaped literal; refusing to export it")

    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=destination.name + ".", dir=destination.parent)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
        os.replace(tmp_name, destination)
    except Exception:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("live_config", type=Path, help="path to the live /data/.hermes/config.yaml export")
    parser.add_argument(
        "--output",
        type=Path,
        default=DESTINATION,
        help="seed path to write (default: railway-runtime-seeds/config.yaml)",
    )
    args = parser.parse_args(argv)
    try:
        export_seed(args.live_config, args.output)
    except (OSError, ValueError) as exc:
        print(f"export_runtime_seed: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
