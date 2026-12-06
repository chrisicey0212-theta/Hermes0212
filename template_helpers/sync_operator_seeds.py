"""Sync operator-owned Railway seeds (SOUL.md, memories) with operator precedence.

SOUL.md and memory are operator-owned state on the persistent volume, unlike
repo-controlled seed skills. The repo may carry a starter/updated copy, but a
redeploy must never clobber operator edits. Per file:
  - target absent                -> seed it (initialize)
  - target == last-seeded digest -> absorb repo update (pristine)
  - target edited / no record    -> preserve; write <stem>.repo-proposed<suffix>
The manifest records only bytes we actually seeded, so 'pristine' is provable.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import sys

MANIFEST = ".operator_seed_manifest.json"
OPERATOR_RELS = ("SOUL.md", "memories/MEMORY.md", "memories/USER.md")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_manifest(home: Path) -> dict[str, str]:
    try:
        raw = json.loads((home / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    files = raw.get("files") if isinstance(raw, dict) else None
    if not isinstance(files, dict):
        return {}
    return {str(rel): str(digest) for rel, digest in files.items()}


def _write_manifest(home: Path, files: dict[str, str]) -> None:
    tmp = home / (MANIFEST + ".tmp")
    tmp.write_text(
        json.dumps({"version": 1, "files": files}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    tmp.replace(home / MANIFEST)


def _proposed_path(target: Path) -> Path:
    return target.with_name(target.stem + ".repo-proposed" + target.suffix)


def _sync_one(seed_root: Path, home: Path, rel: str, manifest: dict[str, str]) -> dict | None:
    seed = seed_root / rel
    if not seed.is_file():
        return None
    if seed.is_symlink():
        raise ValueError(f"refusing symlinked operator seed: {seed}")
    target = home / rel
    if target.is_symlink():
        raise ValueError(f"refusing symlinked operator target: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    new_sha = _sha256(seed)
    proposed = _proposed_path(target)
    if not target.exists():
        shutil.copy2(seed, target)
        manifest[rel] = new_sha
        proposed.unlink(missing_ok=True)
        return {"rel": rel, "action": "initialized"}
    cur_sha = _sha256(target)
    record = manifest.get(rel)
    if record is not None and cur_sha == record:
        if cur_sha != new_sha:
            shutil.copy2(seed, target)
            action = "absorbed"
        else:
            action = "current"
        manifest[rel] = new_sha
        proposed.unlink(missing_ok=True)
        return {"rel": rel, "action": action}
    if cur_sha != new_sha:
        shutil.copy2(seed, proposed)
        return {"rel": rel, "action": "preserved+proposed"}
    proposed.unlink(missing_ok=True)
    return {"rel": rel, "action": "preserved"}


def sync_operator_seeds(seed_root: Path, home: Path) -> list[dict]:
    if not seed_root.is_dir():
        return []
    home.mkdir(parents=True, exist_ok=True)
    manifest = _read_manifest(home)
    results = [result for rel in OPERATOR_RELS if (result := _sync_one(seed_root, home, rel, manifest))]
    _write_manifest(home, manifest)
    return results


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 2:
        print("usage: sync_operator_seeds.py SEED_ROOT HERMES_HOME", file=sys.stderr)
        return 2
    try:
        results = sync_operator_seeds(Path(args[0]), Path(args[1]))
    except (OSError, ValueError) as exc:
        print(f"[operator-seeds] ERROR: {exc}", file=sys.stderr)
        return 1
    for result in results:
        print(f"[operator-seeds] {result['rel']}: {result['action']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
