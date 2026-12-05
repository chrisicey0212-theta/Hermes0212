"""Contract tests for the Railway-seeded Theta SPX analyst skill."""
from pathlib import Path

SKILL_PATH = (
    Path(__file__).resolve().parents[2]
    / "railway-runtime-seeds"
    / "skills"
    / "theta-spx-data-analyst"
    / "SKILL.md"
)


def _skill():
    from agent.skill_utils import parse_frontmatter

    return parse_frontmatter(SKILL_PATH.read_text(encoding="utf-8"))


def test_frontmatter_is_loadable_and_linux_scoped():
    frontmatter, _body = _skill()

    assert frontmatter["name"] == SKILL_PATH.parent.name
    assert len(frontmatter["description"]) <= 60
    assert frontmatter["description"].endswith(".")
    assert frontmatter["platforms"] == ["linux"]


def test_secret_stays_in_terminal_while_execute_code_reads_artifacts():
    _frontmatter, body = _skill()

    assert "`execute_code`" in body and "`terminal`" in body
    terminal_index = body.index("authenticated downloads belong in `terminal`")
    execute_index = body.index("analysis of the downloaded files belongs in `execute_code`")
    assert terminal_index < execute_index
    assert "Never print, paste, commit, or send the key value" in body


def test_reverse_method_requires_web_only_commitment_before_board_data():
    _frontmatter, body = _skill()

    method2 = body.index("### Method 2 — reverse analysis")
    cross_check = body.index("### Two-way comparison")
    section = body[method2:cross_check]
    assert section.index("Before touching Theta pack or board payloads") < section.index("cross-check")
    assert "web-only initial" in section
    assert "endpoint-refined" in section
    comparison = body[cross_check:]
    assert "never the endpoint-refined version" in comparison


def test_data_stack_and_board_only_rules_are_explicit():
    _frontmatter, body = _skill()

    for package in ("pandas", "polars", "pyarrow", "duckdb", "matplotlib", "seaborn", "kaleido", "plotly"):
        assert package in body
    assert "Board-only market data" in body
    assert "Never use Yahoo, stooq, or any external quote/option feed" in body
    assert "America/New_York (ET)" in body
    assert "GET only" in body


def test_live_session_scope_and_trading_contract_are_explicit():
    _frontmatter, body = _skill()

    assert "target is live-session analysis" in body
    assert "DuckDB is only an off-session/history/debug convenience" in body
    assert "never use DuckDB downloads or history files as a substitute" in body
    assert "Gravity: any large gamma/OI/premium bar is a magnet" in body
    assert "defined-risk but still directional at 0-2DTE" in body
    assert "payload.insight_panel.views" in body
    assert "## Pre-output Gate" in body
    assert "independent web evidence was pulled with timestamps" in body
