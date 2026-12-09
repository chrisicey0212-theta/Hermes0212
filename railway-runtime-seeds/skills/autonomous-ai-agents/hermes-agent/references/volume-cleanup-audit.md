# Volume Cleanup Audit — deleting user/repo files safely

Goal: remove files the user wants gone (repo clones, project data, a decommissioned feature's skills/data, scratch copies) from the Hermes volume **without** touching anything the agent runs on. The brain lives on the volume, so an over-broad delete can break the running agent.

## Operation vs data — NEVER delete these
These are the agent's runtime, not user data:
- `$HERMES_HOME/plugins/*` — **never delete plugins**; treat them as inviolable.
- `$HERMES_HOME/installs/**/workspace/` and any `venv`/`site-packages` — Hermes source + Python deps.
- `$HERMES_HOME/{skills,scripts}`, `config.yaml`, `.env`, `state.db`, `SOUL.md`, `cron/jobs.json`.
- pip/uv caches (`cache/uv/archive-*`, `environments/*/venv`) — libraries, not repo copies.

Everything else under the volume (`work/*`, `cache/scratch/*` clones, profile `workspace/`, `spx_journal/`, project data dirs) is a candidate for removal.

## Procedure
1. **Enumerate before deleting.** `du -sh` the candidates and `find` by DIRECTORY, not by filename keyword.
2. **Identify real repo clones by `.git` remote, not by name.** Walk the volume; for each `.git`, read `.git/config`'s `url` and extract `owner/repo` (regex `github\.com[:/](?:[^@/]+@)?([^/]+/[^/.]+)`), redacting any token. A path containing a project-sounding name is NOT proof it is the user's repo.
3. **Peek ambiguous files before deleting:** `head -c 600 <file>`. A name like `digest*.json` may be unrelated research, not the feature's data.
4. **Delete only what the enumeration proved.** `rm -rf` exact paths; no broad wildcards that could over-match.
5. **Multi-profile.** Other profiles under `profiles/<name>/` hold their own copies; strip the same target-category files (skills/data/workspace prompts) there too, but keep each profile's `installs/`, `home/`, `config`, and general-category skills.
6. **Verify after:** `df -h`, recount target dirs (`find ... | wc -l` must be 0), re-run the `.git` remote scan, confirm operation files (`plugins/`, `skills/software-development`, `config.yaml`, `state.db`) still exist.

## Pitfalls (each has cost time)
- **Keyword-grep false positives.** `grep -E 'theta|dashboard|board|pack|seal'` over every `.py` matches Hermes's own runtime (`hermes_cli/dashboard_auth.py`, `kanban_boards`, `onboarding`) and pip libs (`packaging`, `clipboard`, `soundboard`). Prune by directory (`-path '*/venv/*' -prune -o ... -name '*.py' -print`) and confirm identity via `.git` remote or file content — never conclude from the filename keyword alone.
- **Never act on a timed-out clarify.** Deletion is destructive; if you asked scope and got no answer, do not fall back to a broad run — wait for explicit scope text.
- **Scope can narrow mid-run.** When the user refines (e.g. "keep general coding/data, remove only the target category"), re-classify BEFORE executing; discard the earlier broad list.
- **Name similarity != category.** Third-party skill repos (`qwencloud-ai`, `*-skills`) and research digests are not the decommissioned feature; keep them.
