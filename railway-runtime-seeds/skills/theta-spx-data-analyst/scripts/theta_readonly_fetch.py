#!/usr/bin/env python3
"""Fetch Theta Dashboard's authenticated read-only Hermes endpoints to disk.

The Hermes ``execute_code`` sandbox intentionally strips secret-looking environment
variables. Run this helper through ``terminal`` so the key stays in the shell child,
then analyze the downloaded JSON/ZIP files in ``execute_code``. The key value is
never printed or written to the output directory.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import sys
from typing import Iterable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen

DEFAULT_CHARTS = (
    "market_exposure",
    "cross_exec",
    "session_fep",
    "trap_warning",
    "trend_strength",
    "volatility_meter",
    "price_momentum",
    "metric_strip",
    "raw_mechanics",
    "dex_vex",
    "session_flow",
    "session_story",
)
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_-]+$")


class FetchError(RuntimeError):
    pass


def _require_env(name: str) -> str:
    value = os.environ.get(name, "")
    if not value.strip():
        raise FetchError(f"missing required environment variable {name}")
    return value.strip()


def _write(path: Path, raw: bytes) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)
    return len(raw)


def _get(base: str, key: str, path: str, timeout: float) -> tuple[int, bytes, str]:
    parsed_base = urlsplit(base)
    if parsed_base.scheme not in {"http", "https"} or not parsed_base.netloc:
        raise FetchError("THETA_BOARD_INTERNAL_URL must be an http(s) URL")
    request = Request(
        base + path,
        method="GET",
        headers={"X-Theta-Hermes-Key": key, "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=timeout) as response:  # nosec B310
            return (
                response.status,
                response.read(),
                response.headers.get("content-type", ""),
            )
    except HTTPError as exc:
        body = exc.read(4096)
        raise FetchError(
            f"GET {path} failed with HTTP {exc.code}: {body[:240]!r}"
        ) from exc
    except URLError as exc:
        raise FetchError(f"GET {path} failed: {exc.reason}") from exc


def _fetch_json(
    base: str, key: str, path: str, out: Path, filename: str, timeout: float
) -> dict:
    status, raw, _content_type = _get(base, key, path, timeout)
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except ValueError as exc:
        raise FetchError(f"GET {path} did not return JSON") from exc
    size = _write(out / filename, raw)
    return {
        "path": path,
        "status": status,
        "file": filename,
        "bytes": size,
        "json": parsed,
    }


def _fetch_raw(
    base: str, key: str, path: str, out: Path, filename: str, timeout: float
) -> dict:
    status, raw, _content_type = _get(base, key, path, timeout)
    size = _write(out / filename, raw)
    return {"path": path, "status": status, "file": filename, "bytes": size}


def _chart_names(values: Iterable[str]) -> list[str]:
    names: list[str] = []
    for value in values:
        for name in str(value).split(","):
            clean = name.strip()
            if not clean:
                continue
            if not _SAFE_NAME.fullmatch(clean):
                raise FetchError(f"unsafe chart name: {clean!r}")
            if clean not in names:
                names.append(clean)
    return names


def _pack_file_name(path: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._=-]+", "_", path).strip("._")
    return "pack-file__" + (clean[:160] or "unnamed")


def run(args: argparse.Namespace) -> list[dict[str, object]]:
    base = _require_env("THETA_BOARD_INTERNAL_URL").rstrip("/")
    key = _require_env("THETA_HERMES_READONLY_KEY")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, object]] = []
    endpoints = [
        ("/internal/hermes/health", "hermes-health.json"),
        ("/internal/hermes/board-summary", "board-summary.json"),
        ("/internal/hermes/pack/status", "pack-status.json"),
        ("/internal/hermes/pack/manifest", "pack-manifest.json"),
        ("/internal/hermes/debug-summary", "debug-summary.json"),
    ]
    query = urlencode({"symbol": args.symbol, "window": args.window})
    endpoints.append((f"/internal/hermes/charts?{query}", "live-charts.json"))
    for path, filename in endpoints:
        result = _fetch_json(base, key, path, out, filename, args.timeout)
        result.pop("json", None)
        results.append(result)

    for chart in _chart_names(args.chart or []):
        chart_query = urlencode(
            {
                "symbol": args.symbol,
                "window": args.window,
                "include_figures": str(args.include_figures).lower(),
            }
        )
        result = _fetch_json(
            base,
            key,
            f"/internal/hermes/chart/{quote(chart, safe='')}?{chart_query}",
            out,
            f"chart__{chart}.json",
            args.timeout,
        )
        payload = result.pop("json")
        results.append(
            result | {"ok": payload.get("ok"), "pending": payload.get("pending")}
        )

    for pack_path in args.pack_file or []:
        result = _fetch_raw(
            base,
            key,
            "/internal/hermes/pack/file?" + urlencode({"path": pack_path}),
            out,
            _pack_file_name(pack_path),
            args.timeout,
        )
        results.append(result)

    if args.include_pack_zip:
        status, raw, _content_type = _get(
            base, key, "/internal/hermes/pack.zip", args.timeout
        )
        size = _write(out / "ai-pack.zip", raw)
        results.append(
            {
                "path": "/internal/hermes/pack.zip",
                "status": status,
                "file": "ai-pack.zip",
                "bytes": size,
            }
        )
    return results


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", required=True, help="output directory for downloaded JSON/ZIP files"
    )
    parser.add_argument("--symbol", default="SP_COMP")
    parser.add_argument("--window", default="session")
    parser.add_argument(
        "--chart",
        action="append",
        help="chart name to download; comma-separated values are accepted; repeatable",
    )
    parser.add_argument(
        "--all-charts",
        action="store_true",
        help="download every standard Method 2 chart",
    )
    parser.add_argument(
        "--include-figures",
        action="store_true",
        help="include full Plotly figure blobs in chart downloads",
    )
    parser.add_argument(
        "--include-pack-zip",
        action="store_true",
        help="download the already-built canonical pack ZIP",
    )
    parser.add_argument(
        "--pack-file",
        action="append",
        help="pack member path to download through /pack/file; repeatable",
    )
    parser.add_argument("--timeout", type=float, default=20.0)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.all_charts:
        args.chart = list(DEFAULT_CHARTS)
    try:
        results = run(args)
    except FetchError as exc:
        print(f"theta-readonly-fetch ERROR: {exc}", file=sys.stderr)
        return 1
    for result in results:
        extras = []
        if "ok" in result:
            extras.append(f"ok={result['ok']}")
        if "pending" in result:
            extras.append(f"pending={result['pending']}")
        suffix = " " + " ".join(extras) if extras else ""
        print(f"{result['status']} {result['file']} bytes={result['bytes']}{suffix}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
