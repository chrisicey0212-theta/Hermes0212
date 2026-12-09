# This host — runtime facts that are not worth a memory entry

Railway project `Project Theta Dashboard`, service `Hermes Agent`, sfo region, persistent volume at `/data`. Public URL `hermes-agent-production-894b1116.up.railway.app`. Debian 13, Python 3.14, ~46 GB free on the volume.

## execute_code kernel

- Runs the toolchain Python 3.14 (`/opt/hermes/tools/...`), not a project venv.
- Only stdlib plus `requests` / `httpx` are guaranteed. `yaml`, `numpy`, `pandas` are absent by default.
- numpy/pandas installs do not survive: `/opt` is an image layer, so every redeploy wipes them. Reinstall with the toolchain pip binary; `python3 -m pip` fails because the wrapper venv has no pip.
- No docker, no uv on this host. 48 cores, ~260 GB RAM available to the container.
- Re-check imports after a Railway redeploy rather than assuming an earlier install is still there.

## Environment traps

- `LLM_MODEL` and `_MODEL_*_API_KEY` are dead variables: they hold model ids, not keys. Do not read them as credentials.
- Shell expansions of secrets are fine; never print, paste or commit the key value itself.
- Live production surfaces are read-only (GET only), authenticated where required; control/mutation routes are off-limits for monitoring.
- Reasoning display is off (`show_reasoning: false` in the telegram display block). Chris tested both on 2026-12-04 and chose hidden — do not turn it back on to "show work".

## Memory mechanics on this host

- `MEMORY.md` (2,200 chars) and `USER.md` (1,375 chars) live in `~/.hermes/memories/` and are injected as a frozen snapshot at session start.
- Edits persist immediately but do not appear in the running session's prompt until the next session starts — tool responses show live state, the prompt does not.
- Full memory → the tool errors and requires one batch that frees space and adds together; it never silently drops an entry.
