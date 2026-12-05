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
    sync_seed_skills(seeds, target)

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
