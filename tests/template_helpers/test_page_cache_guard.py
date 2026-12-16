"""Mode selection and pressure gate for the page-cache guard."""

from __future__ import annotations

import argparse

from template_helpers import page_cache_guard as g


def _args(**kw) -> argparse.Namespace:
    base = dict(mode="auto", pressure_pct=80, roots=["/tmp"],
                min_mb=1, skip_recent_minutes=15, dry_run=True, verbose=False,
                interval=3600, pressure_poll=300)
    base.update(kw)
    return argparse.Namespace(**base)


def test_auto_is_pressure_off_railway_and_ignores_copied_git_vars(monkeypatch) -> None:
    for marker in list(g._METERED_MARKERS) + ["RAILWAY_GIT_COMMIT_SHA", "RAILWAY_PUBLIC_DOMAIN"]:
        monkeypatch.delenv(marker, raising=False)
    # A VPS env file carries the public-domain and git vars but not the runtime ids.
    monkeypatch.setenv("RAILWAY_GIT_COMMIT_SHA", "deadbeef")
    monkeypatch.setenv("RAILWAY_PUBLIC_DOMAIN", "example.invalid")
    assert g.resolve_mode("auto") == "pressure"

    monkeypatch.setenv("RAILWAY_SERVICE_ID", "svc")
    assert g.resolve_mode("auto") == "metered"


def test_explicit_mode_wins(monkeypatch) -> None:
    monkeypatch.setenv("RAILWAY_SERVICE_ID", "svc")
    assert g.resolve_mode("pressure") == "pressure"
    assert g.resolve_mode("metered") == "metered"


def test_over_pressure_boundary() -> None:
    assert g.over_pressure(799, 1000, 80) is False
    assert g.over_pressure(800, 1000, 80) is True
    # unmeasurable -> keep the old always-evict behaviour
    assert g.over_pressure(None, 1000, 80) is True
    assert g.over_pressure(10, None, 80) is True


def test_once_skips_when_pressure_below_threshold(monkeypatch) -> None:
    monkeypatch.setattr(g, "memory_pressure", lambda: (2 * 1073741824, 8 * 1073741824))
    monkeypatch.setattr(g, "evict", lambda *a, **k: (_ for _ in ()).throw(AssertionError("evicted")))

    stats = g.once(_args(mode="pressure", pressure_pct=80))

    assert stats["skipped"] == "below-pressure"
    assert stats["mode"] == "pressure"
    assert stats["cgroup_used_gb"] == 2.0
    assert stats["cgroup_limit_gb"] == 8.0


def test_once_evicts_above_threshold_and_in_metered_mode(monkeypatch) -> None:
    monkeypatch.setattr(g, "file_cache_bytes", lambda: 1073741824)
    monkeypatch.setattr(g, "evict", lambda *a, **k: {"candidates": 1, "evicted_gb": 0.5})
    monkeypatch.setattr(g.time, "sleep", lambda s: None)

    monkeypatch.setattr(g, "memory_pressure", lambda: (7 * 1073741824, 8 * 1073741824))
    assert g.once(_args(mode="pressure", pressure_pct=80))["evicted_gb"] == 0.5

    # metered never consults pressure: it evicts even when usage is low
    monkeypatch.setattr(g, "memory_pressure", lambda: (1, 8 * 1073741824))
    assert g.once(_args(mode="metered"))["evicted_gb"] == 0.5


def test_short_poll_only_after_a_skip() -> None:
    a = _args(interval=3600, pressure_poll=300)
    # skipping below pressure -> cheap re-check soon
    assert g.next_sleep(a, {"skipped": "below-pressure"}) == 300
    # an eviction pass (or an unmeasurable-cgroup fallback pass) -> full interval
    assert g.next_sleep(a, {"evicted_gb": 0.5}) == 3600
    assert g.next_sleep(a, {}) == 3600
    # poll can never exceed the interval
    assert g.next_sleep(_args(interval=60, pressure_poll=300), {"skipped": "below-pressure"}) == 60
