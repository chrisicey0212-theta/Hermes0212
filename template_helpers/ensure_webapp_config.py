#!/usr/bin/env python3
"""Ensure the gateway-served Webapp block exists in an already-seeded config.

start.sh copies the seed config.yaml only when the home has none, so a deployment
that predates the Webapp switch never receives the new block. This adds it once.

Operator precedence: if a top-level `webapp:` key already exists — whatever its
values, including `enabled: false` — this does nothing. That is the rollback: an
operator who turns the Webapp off stays off across boots.

Dependency-free on purpose: the wrapper venv has no PyYAML, and the block is a
flat top-level mapping, so a column-0 key scan is exact. Appending a new top-level
key is valid YAML and leaves every existing byte, comment and ordering untouched.
"""
from __future__ import annotations

import sys
from pathlib import Path

BLOCK = """
# The gateway serves the browser UI: the Webapp (browser-hosted Hermes Desktop).
# Upstream deprecated the standalone `hermes dashboard`; this is its replacement.
# The gateway binds this port itself, so server.py must NOT also spawn a dashboard
# child on it (webapp_owns_dashboard_port() reads this same block).
# Rollback: set enabled: false — the port returns to the dashboard child.
webapp:
  enabled: true
  host: 127.0.0.1
  port: 9119
  public_url: https://hermes-agent-production-894b1116.up.railway.app
"""


def has_webapp_key(text: str) -> bool:
    """True when a top-level `webapp:` mapping key is already present."""
    for line in text.splitlines():
        if line.startswith((" ", "\t", "#")):
            continue
        key, sep, _ = line.partition(":")
        if sep and key.strip() == "webapp":
            return True
    return False


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: ensure_webapp_config.py <config.yaml>", file=sys.stderr)
        return 2
    path = Path(sys.argv[1])
    if not path.is_file():
        # No config yet: start.sh's seed copy owns this case.
        print(f"[webapp] {path} absent; seed copy will provide it", flush=True)
        return 0
    text = path.read_text(encoding="utf-8")
    if has_webapp_key(text):
        print("[webapp] config already has a webapp block; left untouched", flush=True)
        return 0
    if not text.endswith("\n"):
        text += "\n"
    path.write_text(text + BLOCK, encoding="utf-8")
    print(f"[webapp] added webapp block to {path} (gateway serves the UI on 9119)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())