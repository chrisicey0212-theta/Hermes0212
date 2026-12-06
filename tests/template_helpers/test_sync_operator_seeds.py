"""Behavior tests for operator-owned Railway seed synchronization."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from template_helpers.sync_operator_seeds import MANIFEST, sync_operator_seeds


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_seed(seed_root: Path, rel: str, text: str) -> Path:
    path = seed_root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _manifest(home: Path) -> dict[str, str]:
    raw = json.loads((home / MANIFEST).read_text(encoding="utf-8"))
    return raw["files"]


def test_initialize_seeds_absent_target_and_records_seed_digest(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    seed = _write_seed(seeds, "SOUL.md", "soul v1\n")

    results = sync_operator_seeds(seeds, home)

    assert results == [{"rel": "SOUL.md", "action": "initialized"}]
    assert (home / "SOUL.md").read_text(encoding="utf-8") == "soul v1\n"
    assert _manifest(home)["SOUL.md"] == _sha256(seed)


def test_pristine_target_absorbs_repo_update(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    seed = _write_seed(seeds, "SOUL.md", "soul v1\n")
    sync_operator_seeds(seeds, home)
    seed.write_text("soul v2\n", encoding="utf-8")

    results = sync_operator_seeds(seeds, home)

    assert results == [{"rel": "SOUL.md", "action": "absorbed"}]
    assert (home / "SOUL.md").read_text(encoding="utf-8") == "soul v2\n"
    assert _manifest(home)["SOUL.md"] == _sha256(seed)


def test_operator_edit_is_preserved_and_repo_bytes_are_proposed(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    seed = _write_seed(seeds, "SOUL.md", "soul v1\n")
    sync_operator_seeds(seeds, home)
    original_digest = _manifest(home)["SOUL.md"]
    target = home / "SOUL.md"
    target.write_text("operator soul\n", encoding="utf-8")
    seed.write_text("soul v2\n", encoding="utf-8")

    results = sync_operator_seeds(seeds, home)

    assert results == [{"rel": "SOUL.md", "action": "preserved+proposed"}]
    assert target.read_text(encoding="utf-8") == "operator soul\n"
    assert (home / "SOUL.repo-proposed.md").read_text(encoding="utf-8") == "soul v2\n"
    assert _manifest(home)["SOUL.md"] == original_digest


def test_legacy_unrecorded_target_is_preserved_never_clobbered(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    _write_seed(seeds, "SOUL.md", "repo soul\n")
    home.mkdir()
    target = home / "SOUL.md"
    target.write_text("legacy operator soul\n", encoding="utf-8")

    results = sync_operator_seeds(seeds, home)

    assert results == [{"rel": "SOUL.md", "action": "preserved+proposed"}]
    assert target.read_text(encoding="utf-8") == "legacy operator soul\n"
    assert (home / "SOUL.repo-proposed.md").read_text(encoding="utf-8") == "repo soul\n"
    assert "SOUL.md" not in _manifest(home)


def test_absent_repo_seed_is_noop(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    seeds.mkdir()
    home.mkdir()
    target = home / "SOUL.md"
    target.write_text("operator soul\n", encoding="utf-8")

    assert sync_operator_seeds(seeds, home) == []

    assert target.read_text(encoding="utf-8") == "operator soul\n"
    assert not (home / "SOUL.repo-proposed.md").exists()


def test_repo_proposed_is_removed_once_target_matches_seed(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    seed = _write_seed(seeds, "SOUL.md", "soul v1\n")
    sync_operator_seeds(seeds, home)
    target = home / "SOUL.md"
    target.write_text("operator soul\n", encoding="utf-8")
    seed.write_text("soul v2\n", encoding="utf-8")
    sync_operator_seeds(seeds, home)
    assert (home / "SOUL.repo-proposed.md").exists()
    target.write_text("soul v2\n", encoding="utf-8")

    results = sync_operator_seeds(seeds, home)

    assert results == [{"rel": "SOUL.md", "action": "preserved"}]
    assert not (home / "SOUL.repo-proposed.md").exists()


@pytest.mark.platforms("posix")
def test_symlinked_seed_is_refused(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    real = _write_seed(tmp_path, "real-SOUL.md", "soul\n")
    seeds.mkdir()
    (seeds / "SOUL.md").symlink_to(real)

    with pytest.raises(ValueError, match="refusing symlinked operator seed"):
        sync_operator_seeds(seeds, home)


@pytest.mark.platforms("posix")
def test_symlinked_target_is_refused(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    _write_seed(seeds, "SOUL.md", "soul v1\n")
    outside = tmp_path / "outside.md"
    outside.write_text("outside\n", encoding="utf-8")
    home.mkdir()
    (home / "SOUL.md").symlink_to(outside)

    with pytest.raises(ValueError, match="refusing symlinked operator target"):
        sync_operator_seeds(seeds, home)

    assert outside.read_text(encoding="utf-8") == "outside\n"


def test_memory_rels_are_seeded_like_soul(tmp_path: Path) -> None:
    seeds = tmp_path / "seeds"
    home = tmp_path / "home"
    _write_seed(seeds, "memories/MEMORY.md", "memory\n")
    _write_seed(seeds, "memories/USER.md", "user\n")

    results = sync_operator_seeds(seeds, home)

    assert results == [
        {"rel": "memories/MEMORY.md", "action": "initialized"},
        {"rel": "memories/USER.md", "action": "initialized"},
    ]
    assert (home / "memories" / "MEMORY.md").read_text(encoding="utf-8") == "memory\n"
    assert (home / "memories" / "USER.md").read_text(encoding="utf-8") == "user\n"
    assert "memories/MEMORY.md" in _manifest(home)
    assert "memories/USER.md" in _manifest(home)
