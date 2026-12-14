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
- **Read the whole deploy transcript once before reaching for metrics.** `get_logs(deploymentId, types=["deploy"])` is the cheapest complete boot proof; one read covers the pre-upgrade backup name+size, dependency rebuild, delivery-ledger `CLEAR`, template-config migration, `Updating bundled skills` (seed-sync ran), integration status, `preparation completed … "warnings": []`, the gateway model, `HERMES_DASHBOARD_READY`, and the first `/health` line. Zero warnings + READY + `/health` 200 on the merged sha is a stronger claim than any traffic query, and it arrives in one call.

## 4b. Traffic queries (RailQL) — and what the edge metrics cannot prove

Get the grammar from `railql_schema` rather than guessing; it lists every event source, its labels, its fields and its retention.
- Filters bind labels **inside braces**: `http{deployment="<id>"} rollup count by top 20 (path, http_status)`.
- A bare source is **rows**, and rows have no stages — every aggregation needs a `rollup` first (`rollup count`, `rollup sum(field)`, `rollup p95(field)`). Metrics take pipe stages after the name (`railway.memory.usage | max by top 5 service`).
- Grouping is `by top N (a, b)`; rank labels per-series with `by top N (service), region` when you want every region of the top services.
- A malformed multi-label query can echo the decompiled column list — including the actual row values — inside the error. Treat that as a grammar bug to fix, never as a way to read data.
- **An unauthenticated probe cannot verify a logged-in surface.** Dashboard routes and plugin assets return 401, which proves the auth gate, not the fix. For a change that repairs a logged-in surface (404ing asset, route, loading budget), the correct close-out is *verified by tests + deployed sha; live confirmation needs the owner's authenticated load* — state that gap instead of writing "live-verified".
- **Right after a deploy, the only traffic is yours.** Your own `curl` probes are what the `http` metrics report, so a post-deploy traffic read measures the agent, not users; don't read it as usage and don't attribute its 4xx to the release.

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

## 7. Region move / container restart — the battery, and reading the network logs

A region move reuses the **same volume** but rebuilds and relocates the container. Verify in one pass:

- `describe_service` → `volumes[].region` and `deploy.multiRegionConfig`. The prior region's deployment flips to `REMOVED`; its `createdAt`/`updatedAt` bracket the move window and tell you which log lines predate it.
- Prove the **payload**, not the mount: `df -h /data`, then existence of `/data/.venvs/*`, `/data/toolchain`, `/data/.hermes/{.env,config.yaml,state.db,plugins}`, `/data/work/<repo>`. Used space matching the pre-move figure is the cheapest migration proof.
- Confirm boot re-applied the image-side patches and that the hourly helpers restarted after the move (`pgrep -af <guard>`, plus the guard log's last line dated after the move timestamp).
- `curl /health` → status plus `git_sha` equal to the deployed commit.

**Grep the symbol, never the assignment string.** A patch that rewrites a constant frequently lands it inside a tuple (`_X, _Y = 6000, 10000`), so grepping `_X = 6000` yields 0 hits and reads as "the rebuild rolled my patch back". Grep the identifier and read the whole line before reporting a rollback.

**`drop_cause: TCP_OLD_DATA` with `flow_state: partial` on ingress from `src_port 443`** means a remote server sent bytes on a flow the proxy no longer tracks — a socket we already closed. Expected while or right after a redeploy/region move (in-flight streams die with the old container) and whenever a provider stream is dropped mid-generation. Single-digit `l4_latency_ms` says the path itself is healthy. Treat it as connection churn, not an outage; correlate with `Stream drop` / retry lines in the agent log covering the same minute instead of escalating.

**Measure the network before blaming the backend.** Three timing runs to the provider endpoint separate transport from inference:

```
curl -s -o /dev/null -m 30 \
  -w "connect=%{time_connect}s tls=%{time_appconnect}s ttfb=%{time_starttransfer}s http=%{http_code}\n" \
  -H "Authorization: Bearer $K" <provider-base>/models
```

Single-digit-ms connect and ~70 ms TTFB mean the path is fine and the latency is model-side (reasoning depth, context size, prefill). A non-200 code does not invalidate the timing claim — say so rather than dropping the measurement. Moving nearer the provider's edge shrinks the network term only; never credit a region change for reasoning time.

**Your own shell state goes stale on a restart.** The terminal tool's persisted cwd can point into the dead container, so commands run under a cwd-fallback warning — `cd` explicitly after any move. Everything under `/tmp` and the scratch cache is gone: treat pre-restart scratch files as missing, and keep any artifact the user may ask about later on the volume.
