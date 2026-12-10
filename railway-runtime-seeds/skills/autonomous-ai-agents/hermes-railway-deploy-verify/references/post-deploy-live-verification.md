# Post-deploy live functional verification (Railway wrapper)

After a deploy succeeds, /health + version stamp alone do not prove the core functions work. Run this battery against the LIVE container; every item below was exercised on the v1.0.0 deploy (2026-12-09).

## 1. Provenance & vendored-core integrity
- `cat /opt/hermes/repo/install-stamp.json` — commit must equal the upstream tag commit, `dirty: false`, displayVersion = release.
- Three-way diff to enumerate operator divergences: `sha256sum /opt/hermes/repo/<file>` vs `git show main:<file>` vs `git show <upstream-tag>:<file>` in the local clone. Then `git diff --name-only <upstream-tag> main -- agent/ hermes_cli/ tools/ gateway/ plugins/` — the only core deltas should be deliberate operator ports (e.g. agent/replay_cleanup.py text-block confirmation fix). Anything else = drift, investigate before declaring success.
- Watch for empty-hash traps: `git show <tag>:<path>` on a wrong path returns empty (sha256 e3b0c442...) — locate the real path with `git ls-tree -r --name-only <tag> | grep <name>` (modules move between releases).

## 2. Wrapper admin auth — cookie flow, NOT Basic
- server.py dropped Basic Auth: login is `POST /setup/login` with form fields `username`, `password`, `returnTo`. `/login` is only a redirect shim. PUBLIC_PATHS = {/health, /setup/login, /logout}.
- Read creds from the wrapper process env without printing: parse `/proc/<server.py pid>/environ` (pid from ps). Never echo ADMIN_PASSWORD.
- Success = 302 with Location `/` (or returnTo) + Set-Cookie `hermes_auth`; failure = 302 to `/setup/login?...&error=1`. Do NOT follow redirects when probing — the final status after auto-follow misleads.
- **Secure-cookie trap:** the cookie is `Secure`, so http.cookiejar stores it but refuses to send it over `http://127.0.0.1` — every subsequent GET then 401s even though login succeeded. Capture `Set-Cookie` manually and send it as an explicit `Cookie:` header (the server does not enforce transport security; the flag is browser-side).
- Basic auth against the NATIVE dashboard (127.0.0.1:9119) still serves the SPA shell and /api/status, but its API routes 401 — the supported path is wrapper cookie → proxy.

## 3. Admin API surfaces (v1.0.0 routes)
`/api/models` and `/api/mcp` are 404 — do not conclude the dashboard is broken. Real routes (grep `hermes_cli/web_server.py` + `web_routers/*.py` for exact list):
- `/api/status` → version, config_version
- `/api/env` → variable NAMES (print names only, never values)
- `/api/credentials/pool` → AI API key management
- `/api/providers/custom-endpoints` → custom provider/model entries (check the user's model id appears)
- `/api/mcp/servers` → configured MCP server names
- `/api/config` → full config (do not print; may contain secrets)
POST-only and parameterized routes 404 on GET — expected.

## 4. Persistence, cron, seeds
- `state.db`: `PRAGMA quick_check` + counts of sessions/messages via read-only sqlite URI (`file:...?mode=ro`). Other .db files (shared-state/projects/kanban) have no sessions table.
- `hermes cron doctor` (CLI at /opt/hermes/bin/hermes) + cronjob_manage list: watchdog jobs completed ok, recurring jobs last_status ok.
- Boot seed-sync proof lives in RAILWAY DEPLOY LOGS, not agent.log: `get_logs(deploymentId, types=["deploy"], filter="seed")`. Healthy = every skill `copied=0 removed=0 preserved=0` (or preserved>0 for operator-edited), SOUL/MEMORY `preserved+proposed`, USER `preserved`.

## 5. Tool-path smoke tests
- MCP: one read-only call through an MCP server (e.g. railway get_service_metrics) proves the MCP stack; the /api/mcp/servers list proves config.
- web_search: one small query.
- Delegation: delegate_task a flash one-liner ("Reply exactly SUBAGENT_OK, no tools"). It runs in background — the result re-enters AFTER the turn ends; report it as pending, confirm on arrival, never poll.
- terminal/execute_code/vision are proven by using them in the battery itself.

## 6. Config & cost
- Editing the LIVE /data/.hermes/config.yaml: the patch tool's config guard blocks/reverts direct agent writes ("security-sensitive configuration"). The sanctioned path is `hermes config set <dot.path> <value>` (PATH=/opt/hermes/bin), then read back with `hermes config get`. The CLI round-trips via hermes_yaml (comments preserved; string values may gain quotes — semantically identical). Back up the file to scratch first.
- Live config keys: the execute_code kernel AND /opt/hermes/venv/bin/python may lack yaml — extract uncommented keys with grep/awk section walkers instead of guessing interpreters. Distinguish `agent.max_iterations` (main agent) from `delegation.max_iterations` (subagents; unset = NO cap since v1.0.0).
- delegation limits and skills.index_desc_limit are read PER CALL by the core (delegate_task_tool get_definitions; skill_utils.get_skill_desc_limit) — live config edits take effect without a gateway restart.
- Cost: quote metered `MEMORY_USAGE_GB` from get_service_metrics (includes page cache); build spikes show in the 1h max.
