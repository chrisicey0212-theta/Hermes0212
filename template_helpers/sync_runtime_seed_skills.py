"""Sync repo-controlled Railway seed skills into the persistent Hermes home.

Seed skills are code owned by the image, unlike config.yaml/SOUL.md/credentials.
Reapply them on boot while preserving operator-added extra files. A manifest lets
later boots remove files that were previously seed-managed but disappeared from the
repo seed; files the operator added outside that manifest are left alone. Repo
updates are copied only into absent files or files still byte-identical to the
last seed-managed digest, so operator edits survive both sync and retirement.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

MANIFEST = ".railway_seed_manifest.json"
SKILL_DOC = "SKILL.md"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_relative(path: Path) -> str:
    rel = path.as_posix()
    if rel.startswith("/") or any(part in ("", ".", "..") for part in path.parts):
        raise ValueError(f"unsafe seed-relative path: {rel}")
    return rel


def _seed_files(seed: Path) -> dict[str, str]:
    files: dict[str, str] = {}
    for root, dirnames, filenames in os.walk(seed):
        dirnames[:] = sorted(name for name in dirnames if name != "__pycache__")
        root_path = Path(root)
        for filename in sorted(filenames):
            if filename == MANIFEST or filename.endswith((".pyc", ".pyo")):
                continue
            path = root_path / filename
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"refusing non-regular seed file: {path}")
            rel = _safe_relative(path.relative_to(seed))
            files[rel] = _sha256(path)
    return files


def _discover_seed_skills(seed_root: Path) -> list[tuple[str, Path]]:
    skills: list[tuple[str, Path]] = []
    for root, dirnames, filenames in os.walk(seed_root):
        dirnames[:] = sorted(
            name for name in dirnames if name != "__pycache__" and not name.startswith(".")
        )
        root_path = Path(root)
        if SKILL_DOC not in filenames:
            continue
        rel_path = root_path.relative_to(seed_root)
        if not rel_path.parts:
            raise ValueError(f"seed root cannot itself be a skill: {seed_root}")
        skills.append((_safe_relative(rel_path), root_path))
        # A skill may contain scripts/references, but not a second nested skill.
        dirnames[:] = []
    return sorted(skills)


def _target_manifest_skills(target_root: Path) -> list[tuple[str, Path]]:
    if not target_root.is_dir():
        return []
    skills: list[tuple[str, Path]] = []
    for root, dirnames, filenames in os.walk(target_root):
        dirnames[:] = sorted(
            name for name in dirnames if name != "__pycache__" and not name.startswith(".")
        )
        root_path = Path(root)
        if MANIFEST not in filenames:
            continue
        rel_path = root_path.relative_to(target_root)
        if rel_path.parts:
            skills.append((_safe_relative(rel_path), root_path))
        dirnames[:] = []
    return sorted(skills)


def _read_manifest(target: Path) -> dict[str, str]:
    path = target / MANIFEST
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    files = raw.get("files") if isinstance(raw, dict) else None
    if not isinstance(files, dict):
        return {}
    return {str(rel): str(digest) for rel, digest in files.items()}


def _write_manifest(target: Path, files: dict[str, str], seed_rel: str) -> None:
    path = target / MANIFEST
    tmp = target / (MANIFEST + ".tmp")
    tmp.write_text(
        json.dumps({"version": 1, "seed": seed_rel, "files": files}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(path)


def _remove_retired_seed_files(
    target: Path, old_files: dict[str, str], new_files: dict[str, str]
) -> list[str]:
    removed: list[str] = []
    for rel in sorted(set(old_files) - set(new_files)):
        old_digest = old_files[rel]
        path = target / rel
        try:
            if path.is_symlink() or not path.is_file():
                continue
            # Delete a retired file only when it still carries the seed-managed bytes.
            # A user edit becomes operator content and survives the sync.
            if _sha256(path) != old_digest:
                continue
            path.unlink()
            removed.append(rel)
        except OSError:
            continue
    # Prune directories left empty by retired files, deepest first, but never target itself.
    for root, dirnames, _filenames in os.walk(target, topdown=False):
        root_path = Path(root)
        if root_path == target:
            continue
        try:
            root_path.rmdir()
        except OSError:
            pass
    return removed


def _prune_empty_dirs(path: Path, stop: Path) -> None:
    current = path
    while current != stop:
        try:
            current.rmdir()
        except OSError:
            return
        if current.parent == current:
            return
        current = current.parent


def sync_seed_skill(seed: Path, target_root: Path, seed_root: Path | None = None) -> dict[str, object]:
    if not seed.is_dir() or seed.is_symlink():
        raise ValueError(f"seed skill is not a real directory: {seed}")
    seed_rel = seed.name if seed_root is None else _safe_relative(seed.relative_to(seed_root))
    target = target_root / seed_rel
    if target.is_symlink():
        raise ValueError(f"refusing symlinked seed target: {target}")
    target.mkdir(parents=True, exist_ok=True)

    new_files = _seed_files(seed)
    old_files = _read_manifest(target)
    removed = _remove_retired_seed_files(target, old_files, new_files)

    copied: list[str] = []
    preserved: list[str] = []
    for rel in sorted(new_files):
        source = seed / rel
        destination = target / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.is_symlink():
            raise ValueError(f"refusing symlinked seed file target: {destination}")
        if not destination.is_file():
            shutil.copy2(source, destination)
            copied.append(rel)
            continue
        cur_sha = _sha256(destination)
        if cur_sha == new_files[rel]:
            continue
        old_digest = old_files.get(rel)
        if old_digest is not None and cur_sha == old_digest:
            shutil.copy2(source, destination)
            copied.append(rel)
        else:
            preserved.append(rel)
    _write_manifest(target, new_files, seed_rel)
    return {
        "skill": seed_rel,
        "copied": copied,
        "removed": removed,
        "preserved": preserved,
        "files": len(new_files),
    }


def _retire_missing_seed_skills(
    seed_skill_paths: set[str], target_root: Path
) -> list[dict[str, object]]:
    retired: list[dict[str, object]] = []
    for rel, target in _target_manifest_skills(target_root):
        if rel in seed_skill_paths:
            continue
        if target.is_symlink():
            raise ValueError(f"refusing symlinked retired seed target: {target}")
        old_files = _read_manifest(target)
        removed = _remove_retired_seed_files(target, old_files, {})
        try:
            (target / MANIFEST).unlink()
        except FileNotFoundError:
            pass
        _prune_empty_dirs(target, target_root)
        retired.append(
            {"skill": rel, "copied": [], "removed": removed, "preserved": [], "files": 0}
        )
    return retired


def sync_seed_skills(seed_root: Path, target_root: Path) -> list[dict[str, object]]:
    if not seed_root.is_dir():
        return []
    target_root.mkdir(parents=True, exist_ok=True)
    seeds = _discover_seed_skills(seed_root)
    results = [sync_seed_skill(seed, target_root, seed_root) for _rel, seed in seeds]
    results.extend(_retire_missing_seed_skills({rel for rel, _seed in seeds}, target_root))
    return results


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print(
            "usage: sync_runtime_seed_skills.py SEED_SKILLS_DIR TARGET_SKILLS_DIR",
            file=sys.stderr,
        )
        return 2
    try:
        results = sync_seed_skills(Path(args[0]), Path(args[1]))
    except (OSError, ValueError) as exc:
        print(f"[runtime-seed-skills] ERROR: {exc}", file=sys.stderr)
        return 1
    for result in results:
        print(
            "[runtime-seed-skills] {skill}: files={files} copied={copied} "
            "removed={removed} preserved={preserved}".format(
                skill=result["skill"],
                files=result["files"],
                copied=len(result["copied"]),
                removed=len(result["removed"]),
                preserved=len(result["preserved"]),
            )
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
