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

## Notes
- The bulk of template `.py` (server.py, template_helpers, ~3.6k vendored core) is the application/template, present in every Hermes template — not "extra". "Extra" relative to the template = fork-specific image code (gone on switch to template) vs volume custom code (survives).
- Provider defaults differ per template, but an existing volume's `config.yaml` wins, so the provider is not re-pointed by a switch.
