#!/usr/bin/env python3
"""Re-apply the Honcho injection-size fix after a plugin install or update.

Why: plugin 1.3.0 hardcodes `_INJECTION_MAX_CHARS = 600` in
plugins/honcho/session_context.py:16, and the documented knob
(`dialecticMaxChars`) is listed in host_config.DEAD_KEYS, so it is stripped and
cannot be used. 600 chars is ~150 tokens.

Honcho's own docs size context in TOKENS, not characters: get-context shows
`context(tokens=1500)` as the small-model example and `tokens=2000-3000` for
larger conversations. A 600-char supplement sits an order of magnitude under
the smallest published example, so the fix restores the documented floor.

Idempotent: rewrites the constant only when it differs, keeps a .bak beside it,
and never raises an error that could block boot.
"""
import argparse, os, re, sys

TARGET = "/data/.hermes/plugins/honcho/session_context.py"
PATTERN = re.compile(r"^(_INJECTION_MAX_CHARS, _DIALECTIC_MAX_INPUT_CHARS = )(\d+)(, )(\d+)$", re.MULTILINE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chars", type=int, default=6000,
                    help="injection cap in characters; default 6000 ~= 1500 tokens, the smallest example in Honcho's get-context docs")
    ap.add_argument("--path", default=TARGET)
    ap.add_argument("--check", action="store_true", help="report only, change nothing")
    a = ap.parse_args()

    if not os.path.isfile(a.path):
        print(f"skip: {a.path} not installed", file=sys.stderr)
        return 0
    src = open(a.path, encoding="utf-8").read()
    m = PATTERN.search(src)
    if not m:
        print(f"skip: constant line not found in {a.path} (plugin changed shape; re-check by hand)", file=sys.stderr)
        return 0

    current = int(m.group(2))
    dialectic = m.group(4)
    if current >= a.chars:
        print(f"ok: injection cap already {current} chars (>= {a.chars}); nothing to do")
        return 0
    if a.check:
        print(f"would raise: {current} -> {a.chars} chars")
        return 0

    new_line = f"{m.group(1)}{a.chars}{m.group(3)}{dialectic}"
    updated = src[:m.start()] + new_line + src[m.end():]
    try:
        with open(a.path + ".bak", "w", encoding="utf-8") as fh:
            fh.write(src)
        tmp = a.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(updated)
        os.replace(tmp, a.path)
    except OSError as e:
        print(f"failed: {e}", file=sys.stderr)
        return 1
    print(f"patched: injection cap {current} -> {a.chars} chars in {a.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())