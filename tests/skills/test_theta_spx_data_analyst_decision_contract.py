"""Contract tests for the seeded Railway SPX analyst decision rules."""

from pathlib import Path

from agent.skill_utils import parse_frontmatter

REPO = Path(__file__).resolve().parents[2]
SKILL_PATH = (
    REPO
    / "railway-runtime-seeds"
    / "skills"
    / "research"
    / "theta-spx-data-analyst"
    / "SKILL.md"
)


def _document():
    return parse_frontmatter(SKILL_PATH.read_text(encoding="utf-8"))


def test_frontmatter_identity_remains_valid():
    metadata, _ = _document()

    assert metadata["name"] == "theta-spx-data-analyst"
    assert metadata["description"].endswith(".")
    assert metadata["platforms"] == ["linux"]
    assert "trading" in metadata["metadata"]["hermes"]["tags"]


def test_operator_skill_precedence_is_explicit():
    _, body = _document()

    assert "## Authority and precedence" in body
    assert "operator skill `spx-30min-decision`" in body
    assert "governs the broader SPX decision contract" in body
    assert "never override this seed's Railway read-only transport constraints" in body
    assert "fallback authority for fresh deployments" in body


def test_decision_contract_preserves_binding_rules():
    _, body = _document()

    required = (
        "**Dual-brain cross-check.**",
        "Parent = qwen4-max",
        "`deepseek-v4.1-flash` through the same Qwen Token Plan API",
        "The parent fires AlphaAI and Parallel MCP once",
        "Report both independent reads",
        "**Instruments are directional.**",
        "credit spreads, broken-wing butterflies (BWB), and iron condors",
        "**Three-track completeness gate.**",
        "blind `step1_raw` → `step2_board`",
        "**Decision journal.**",
        "window+30m score it against the realized board path (`theta_agg`)",
        "accuracy outranks speed",
    )
    for text in required:
        assert text in body, text


def test_performative_warning_artifacts_stay_removed():
    _, body = _document()

    assert "警號" not in body
    assert "紅旗" not in body
    assert "Risk discipline: <one short overtrading/defined-risk warning>" not in body


def test_pitfalls_keep_instrument_and_wall_label_cautions():
    _, body = _document()
    pitfalls = body.split("## Pitfalls", 1)[1].split("## Verification", 1)[0]

    assert "widows/orphans exist on both sides" in pitfalls
    assert "**Instruments are still directional (Chris).**" in pitfalls
    assert "**Wall labels are not interchangeable.**" in pitfalls
    assert "never substitute one label for another or average them" in pitfalls
