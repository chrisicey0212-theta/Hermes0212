"""Contract tests for the Railway routing-only seed layout."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SEEDS = REPO / "railway-runtime-seeds" / "skills"
SOUL = REPO / "railway-runtime-seeds" / "SOUL.md"


def test_soul_routes_perplexity_research_without_endpoint_detail() -> None:
    soul = SOUL.read_text(encoding="utf-8")

    assert "perplexity-style-research" in soul
    assert "Parallel is one possible backend, not the definition of deep search" in soul
    assert "SOUL and memory are routing indices, not procedure stores" in soul
    assert "/internal/hermes/board-summary" not in soul


def test_seed_skills_use_tidy_categories() -> None:
    assert (SEEDS / "research" / "perplexity-style-research" / "SKILL.md").is_file()
    assert (SEEDS / "research" / "theta-spx-data-analyst" / "SKILL.md").is_file()
    assert (SEEDS / "devops" / "theta-dashboard-data-retention" / "SKILL.md").is_file()
    assert not (SEEDS / "parallel-deep-research").exists()
    assert not (SEEDS / "theta-spx-data-analyst").exists()
    assert not (SEEDS / "theta-dashboard-data-retention").exists()


def test_perplexity_seed_is_engine_loop_not_parallel_only() -> None:
    skill = (SEEDS / "research" / "perplexity-style-research" / "SKILL.md").read_text(
        encoding="utf-8"
    )

    assert "Emulate the logic, not the brand" in skill
    assert "Parallel `web_research` is one backend for that loop, not a requirement" in skill
    assert "iterative Keenable/model-driven search" in skill
