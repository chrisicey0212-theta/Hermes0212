"""A backend-only dashboard plugin must not advertise a frontend bundle it does not ship.

The SPA loads ``manifest.entry`` unconditionally as a ``<script src>``. Defaulting every
manifest to ``dist/index.js`` made the browser fetch that path for plugins that ship only a
backend ``api`` (e.g. hermes-mobile-app-connector: ``api`` + ``tab.hidden``, no ``dist/``),
so every dashboard load logged a 404 for a file that never existed.
"""
from hermes_cli.web_server_dashboard import _dashboard_plugin_entry


def _manifest(**extra):
    base = {"name": "backend-only", "api": "plugin_api.py", "tab": {"hidden": True}}
    base.update(extra)
    return base


def test_backend_only_plugin_without_a_bundle_reports_no_entry(tmp_path):
    (tmp_path / "plugin_api.py").write_text("# backend only\n")
    entry = _dashboard_plugin_entry(_manifest(), "backend-only", tmp_path, "user")
    assert entry["entry"] is None
    assert entry["has_api"] is True


def test_plugin_shipping_the_default_bundle_still_gets_the_default_entry(tmp_path):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.js").write_text("// bundle\n")
    entry = _dashboard_plugin_entry(_manifest(), "backend-only", tmp_path, "user")
    assert entry["entry"] == "dist/index.js"


def test_explicit_entry_is_honoured_even_when_the_file_is_absent(tmp_path):
    """An explicit declaration is the author's contract; only the *default* is existence-gated."""
    entry = _dashboard_plugin_entry(_manifest(entry="custom/bundle.mjs"), "backend-only", tmp_path, "user")
    assert entry["entry"] == "custom/bundle.mjs"


def test_empty_string_entry_does_not_resurrect_the_default(tmp_path):
    entry = _dashboard_plugin_entry(_manifest(entry=""), "backend-only", tmp_path, "user")
    assert entry["entry"] is None


def test_explicit_empty_entry_wins_even_when_a_bundle_is_on_disk(tmp_path):
    """Presence, not truthiness: an author who wrote entry="" disabled the bundle, and a
    stray dist/index.js must not silently re-enable it."""
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.js").write_text("// stray bundle\n")
    entry = _dashboard_plugin_entry(_manifest(entry=""), "backend-only", tmp_path, "user")
    assert entry["entry"] is None


def test_absent_entry_with_a_bundle_on_disk_still_defaults(tmp_path):
    """The implicit default is existence-gated, so a shipped bundle is picked up."""
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.js").write_text("// bundle\n")
    entry = _dashboard_plugin_entry({"name": "backend-only", "api": "plugin_api.py"}, "backend-only", tmp_path, "user")
    assert entry["entry"] == "dist/index.js"
