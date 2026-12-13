# Railway Hermes template landscape

Verified marketplace-code -> source mapping and recommendation for choosing or switching a Hermes Railway deploy. Query live with `mcp__railway__search_templates` / `describe_template`; this is the distilled comparison. Descriptions drift — re-verify before an actual switch.

## Mapping
- **`hermes-agent-ai`** -> `repo:praveen-ks-2001/hermes-agent-template`, volume `/data`, source-build, admin server (`server.py`, Starlette+Uvicorn) on `PORT` 8642, vars `ADMIN_USERNAME`/`ADMIN_PASSWORD`. Most-deployed template. **This is the base chrisicey0212-theta/Hermes-agent forks**, and the only template verified to carry the operator-precedence seed-sync (`sync_operator_seeds.py`, `sync_runtime_seed_skills.py`). Recommended default and lowest-risk switch (same codebase as the fork).
- **`hermes-railway-template`** -> `repo:lovexbytes/hermes-railway-template#main`, volume `/data`, runs the official `nousresearch/hermes-agent` image, version via `HERMES_IMAGE_VERSION` (`latest`/`main`/release tag). `HERMES_GIT_REF` is a deprecated legacy source-build path that triggers GitHub 429s — avoid it. High-deploy. Best fit for "no repo to maintain, update by pulling an image tag" while keeping `/data`. Different wrapper -> verify its boot/persistence before switching.
- **`hermes-agent`** -> `repo:arjunkomath/hermes-agent-railway-template`, volume `/data`, Python web mgmt layer + Basic Auth, gateway as managed subprocess.
- **`hermes-agent-023`** -> `image:nousresearch/hermes-agent:v0.23.4` (official image, pinned), volume **`/opt/data`** (not `/data`), dashboard behind Basic Auth; upgrade by changing the image tag, never run `hermes update` in-container. **Avoid for an existing `/data` brain**: `/opt/data` != `HERMES_HOME=/data/.hermes`, so it needs a `HERMES_HOME` migration.

## Decision
- Need the operator-state guarantee (SOUL/memory/skills/config never clobbered) + lowest-risk switch -> **praveen-ks-2001 (`hermes-agent-ai`)**. It is the fork base and the only one with the verified seed-sync.
- Need zero repo maintenance, update by image tag, keep `/data` -> **lovexbytes (`hermes-railway-template`)**; confirm its boot logic first.
- Any `/opt/data`-mount template -> only for a fresh deploy or after `HERMES_HOME` migration.

## Forking the official repo directly (not a marketplace template)

Pointing the service at a fork of `NousResearch/hermes-agent` — rather than at a marketplace template — is the worst of the source-switch options. Verified against the official v1.0.2 tree; re-verify with `git ls-tree` / `git show <ref>:Dockerfile` / `git show <ref>:docker/s6-rc.d/dashboard/run` before repeating the answer.

- **Wrong home.** The Dockerfile sets `HERMES_HOME=/opt/data`, `HERMES_WRITE_SAFE_ROOT=/opt/data`, `HOME=/opt/data`, and `VOLUME ["/opt/data"]`. A `/data` mount is never read, so boot is amnesiac — no `config.yaml`, `.env`, Telegram token, SOUL, or `state.db` — and anything it writes lands outside the volume and dies on redeploy.
- **No gateway.** `CMD []` plus the wrapper rule "no args → exec `hermes`" runs the bare CLI; the `main-hermes` s6 service documents itself as a no-op that sleeps forever. Per-profile gateways register dynamically, so nothing is configured to serve Telegram.
- **No dashboard.** `docker/s6-rc.d/dashboard/run` exits 0 (its finish returns 125 = permanent failure, do not restart) unless `HERMES_DASHBOARD` is truthy. When enabled it binds `HERMES_DASHBOARD_PORT` default **9119**, not 8642, and fails closed on non-loopback binds without `HERMES_DASHBOARD_BASIC_AUTH_USERNAME`+`_PASSWORD` or `HERMES_DASHBOARD_OAUTH_CLIENT_ID`; `HERMES_DASHBOARD_INSECURE` is accepted and ignored.
- **No Railway layer.** Zero files in the upstream tree match "railway" — no `railway.toml`, `start.sh`, `server.py`, `template_helpers`, `railway-runtime-seeds`. The wrapper's `ADMIN_PASSWORD`/`ADMIN_USERNAME` are meaningless there, and the domain's targetPort 8642 points at nothing.
- **s6 supervision expects PID 1.** The dispatcher falls back for wrapped runtimes but warns that supervised services are unavailable.
- **Heavier build.** ~600-line multi-stage Dockerfile with separate frontend, webapp and icons stages plus Playwright browsers — far costlier than the wrapper build.
- **Public by construction.** A GitHub fork of a public repo cannot be made private, so any commit pushed to it is public.
- **Outcome to report:** the deployment builds and looks live but serves nothing, while the real brain sits untouched on the volume. Not data loss — recoverable by switching the source back to the operator repo.

## Notes
- The bulk of template `.py` (server.py, template_helpers, ~3.6k vendored core) is the application/template, present in every Hermes template — not "extra". "Extra" relative to the template = fork-specific image code (gone on switch to template) vs volume custom code (survives).
- Provider defaults differ per template, but an existing volume's `config.yaml` wins, so the provider is not re-pointed by a switch.
