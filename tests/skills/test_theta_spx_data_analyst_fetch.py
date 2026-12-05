"""Behavior tests for the Railway theta-spx-data-analyst fetch helper."""

from __future__ import annotations

import importlib.util
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

import pytest

SKILL_SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "railway-runtime-seeds"
    / "skills"
    / "research"
    / "theta-spx-data-analyst"
    / "scripts"
    / "theta_readonly_fetch.py"
)
SECRET = "test-only-theta-readonly-key-32chars"


@pytest.fixture(scope="module")
def fetch_mod():
    spec = importlib.util.spec_from_file_location("theta_readonly_fetch", SKILL_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def readonly_server():
    requests: list[dict[str, str]] = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            requests.append(
                {
                    "method": "GET",
                    "path": self.path,
                    "key": self.headers.get("X-Theta-Hermes-Key", ""),
                }
            )
            if self.path.startswith("/internal/hermes/pack.zip"):
                body = b"PK\x03\x04fixture"
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
            elif self.path.startswith("/internal/hermes/pack/file"):
                body = b"# markdown pack member\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/markdown")
            elif self.path.startswith("/internal/hermes/chart/market_exposure"):
                body = json.dumps(
                    {"ok": True, "pending": False, "payload": {"spot": 6000}}
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
            else:
                body = json.dumps({"ok": True}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            requests.append({"method": "POST", "path": self.path, "key": ""})
            self.send_response(405)
            self.end_headers()

        def log_message(self, _format, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}", requests
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_fetch_writes_readonly_payloads_without_leaking_key(
    fetch_mod, readonly_server, tmp_path, monkeypatch, capsys
):
    base, requests = readonly_server
    monkeypatch.setenv("THETA_BOARD_INTERNAL_URL", base)
    monkeypatch.setenv("THETA_HERMES_READONLY_KEY", SECRET)
    out = tmp_path / "out"

    code = fetch_mod.main(
        [
            "--out",
            str(out),
            "--chart",
            "market_exposure",
            "--pack-file",
            "step2_board/now.json",
            "--include-pack-zip",
        ]
    )

    assert code == 0
    stdout = capsys.readouterr().out
    assert SECRET not in stdout
    assert requests and all(request["method"] == "GET" for request in requests)
    assert all(request["key"] == SECRET for request in requests)
    assert any(
        request["path"].startswith("/internal/hermes/chart/market_exposure?")
        for request in requests
    )
    assert any(
        request["path"].startswith("/internal/hermes/pack/file?")
        for request in requests
    )
    assert (out / "hermes-health.json").is_file()
    assert (
        json.loads((out / "chart__market_exposure.json").read_text())["payload"]["spot"]
        == 6000
    )
    assert (out / "ai-pack.zip").read_bytes() == b"PK\x03\x04fixture"
    assert (
        out / "pack-file__step2_board_now.json"
    ).read_text() == "# markdown pack member\n"
    for file in out.iterdir():
        assert SECRET not in file.read_bytes().decode("utf-8", errors="ignore")


def test_fetch_rejects_unsafe_chart_name(
    fetch_mod, readonly_server, tmp_path, monkeypatch, capsys
):
    base, requests = readonly_server
    monkeypatch.setenv("THETA_BOARD_INTERNAL_URL", base)
    monkeypatch.setenv("THETA_HERMES_READONLY_KEY", SECRET)

    code = fetch_mod.main(["--out", str(tmp_path / "out"), "--chart", "../health"])

    assert code == 1
    assert "unsafe chart name" in capsys.readouterr().err
    assert not any(
        request["path"].startswith("/internal/hermes/chart/") for request in requests
    )


def test_fetch_rejects_non_http_base_url(fetch_mod, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("THETA_BOARD_INTERNAL_URL", "file:///etc/passwd")
    monkeypatch.setenv("THETA_HERMES_READONLY_KEY", SECRET)

    code = fetch_mod.main(["--out", str(tmp_path / "out")])

    assert code == 1
    assert "http(s) URL" in capsys.readouterr().err
