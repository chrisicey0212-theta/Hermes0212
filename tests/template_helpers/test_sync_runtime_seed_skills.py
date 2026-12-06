"""Behavior tests for Railway runtime seed skill synchronization."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from template_helpers.sync_runtime_seed_skills import MANIFEST, sync_seed_skills


def test_sync_updates_seed_files_and_preserves_operator_extras(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("v1\n", encoding="utf-8")
    (skill / "scripts").mkdir()
    (skill / "scripts" / "helper.py").write_text("print('v1')\n", encoding="utf-8")

    assert sync_seed_skills(seeds, target)[0]["skill"] == "theta-skill"
    target_skill = target / "theta-skill"
    assert (target_skill / "SKILL.md").read_text(encoding="utf-8") == "v1\n"

    (target_skill / "operator-notes.md").write_text("keep me\n", encoding="utf-8")
    (skill / "SKILL.md").write_text("v2\n", encoding="utf-8")
    result = sync_seed_skills(seeds, target)[0]

    assert result["copied"] == ["SKILL.md"]
    assert result["preserved"] == []
    assert (target_skill / "SKILL.md").read_text(encoding="utf-8") == "v2\n"
    assert (target_skill / "operator-notes.md").read_text(
        encoding="utf-8"
    ) == "keep me\n"
    manifest = json.loads((target_skill / MANIFEST).read_text(encoding="utf-8"))
    assert "SKILL.md" in manifest["files"]
    assert "operator-notes.md" not in manifest["files"]


def test_sync_removes_only_unmodified_retired_seed_files(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("seed skill\n", encoding="utf-8")
    (skill / "obsolete.md").write_text("seed bytes\n", encoding="utf-8")
    (skill / "edited.md").write_text("original\n", encoding="utf-8")
    sync_seed_skills(seeds, target)

    (skill / "obsolete.md").unlink()
    (skill / "edited.md").unlink()
    target_skill = target / "theta-skill"
    (target_skill / "edited.md").write_text("operator edit\n", encoding="utf-8")
    sync_seed_skills(seeds, target)

    assert not (target_skill / "obsolete.md").exists()
    assert (target_skill / "edited.md").read_text(encoding="utf-8") == "operator edit\n"


def test_sync_preserves_nested_seed_category_path(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "research" / "perplexity-style-research"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("research skill\n", encoding="utf-8")

    result = sync_seed_skills(seeds, target)[0]

    assert result["skill"] == "research/perplexity-style-research"
    assert (target / "research" / "perplexity-style-research" / "SKILL.md").read_text(
        encoding="utf-8"
    ) == "research skill\n"


def test_sync_moves_seed_skill_into_category_and_retires_flat_copy(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("seed skill\n", encoding="utf-8")
    sync_seed_skills(seeds, target)

    categorized = seeds / "research" / "theta-skill"
    categorized.mkdir(parents=True)
    (categorized / "SKILL.md").write_text("seed skill\n", encoding="utf-8")
    (skill / "SKILL.md").unlink()
    skill.rmdir()

    results = sync_seed_skills(seeds, target)

    by_name = {result["skill"]: result for result in results}
    assert "research/theta-skill" in by_name
    assert "theta-skill" in by_name
    assert not (target / "theta-skill").exists()
    assert (target / "research" / "theta-skill" / "SKILL.md").read_text(
        encoding="utf-8"
    ) == "seed skill\n"


def test_sync_retires_missing_seed_skill_without_touching_operator_extras(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    old_skill = seeds / "parallel-deep-research"
    old_skill.mkdir(parents=True)
    (old_skill / "SKILL.md").write_text("old seed\n", encoding="utf-8")
    sync_seed_skills(seeds, target)

    (old_skill / "SKILL.md").unlink()
    old_skill.rmdir()
    target_skill = target / "parallel-deep-research"
    (target_skill / "operator-notes.md").write_text("keep me\n", encoding="utf-8")

    results = sync_seed_skills(seeds, target)

    assert len(results) == 1
    assert results[0]["skill"] == "parallel-deep-research"
    assert not (target_skill / "SKILL.md").exists()
    assert not (target_skill / MANIFEST).exists()
    assert (target_skill / "operator-notes.md").read_text(encoding="utf-8") == "keep me\n"


def test_sync_copies_new_absent_seed_file(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("v1\n", encoding="utf-8")
    sync_seed_skills(seeds, target)

    (skill / "helper.md").write_text("helper\n", encoding="utf-8")
    result = sync_seed_skills(seeds, target)[0]

    assert result["copied"] == ["helper.md"]
    assert (target / "theta-skill" / "helper.md").read_text(encoding="utf-8") == "helper\n"


def test_sync_preserves_operator_edited_seed_file_on_repo_update(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("v1\n", encoding="utf-8")
    sync_seed_skills(seeds, target)
    target_file = target / "theta-skill" / "SKILL.md"
    target_file.write_text("operator edit\n", encoding="utf-8")
    (skill / "SKILL.md").write_text("v2\n", encoding="utf-8")

    result = sync_seed_skills(seeds, target)[0]

    assert result["copied"] == []
    assert result["preserved"] == ["SKILL.md"]
    assert target_file.read_text(encoding="utf-8") == "operator edit\n"


def test_sync_already_current_file_is_noop(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("v1\n", encoding="utf-8")
    sync_seed_skills(seeds, target)

    result = sync_seed_skills(seeds, target)[0]

    assert result["copied"] == []
    assert result["preserved"] == []
    assert result["removed"] == []


def test_sync_preserves_new_seed_file_colliding_with_unrecorded_operator_file(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("v1\n", encoding="utf-8")
    sync_seed_skills(seeds, target)
    operator_file = target / "theta-skill" / "notes.md"
    operator_file.write_text("operator notes\n", encoding="utf-8")
    (skill / "notes.md").write_text("seed notes\n", encoding="utf-8")

    result = sync_seed_skills(seeds, target)[0]

    assert result["copied"] == []
    assert result["preserved"] == ["notes.md"]
    assert operator_file.read_text(encoding="utf-8") == "operator notes\n"


@pytest.mark.platforms("posix")
def test_sync_refuses_symlinked_target(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    target = tmp_path / "target"
    outside = tmp_path / "outside"
    outside.mkdir()
    skill = seeds / "theta-skill"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("v1\n", encoding="utf-8")
    target.mkdir()
    (target / "theta-skill").symlink_to(outside, target_is_directory=True)

    try:
        sync_seed_skills(seeds, target)
    except ValueError as exc:
        assert "refusing symlinked seed target" in str(exc)
    else:
        raise AssertionError("symlinked target was not refused")
    assert not (outside / "SKILL.md").exists()
