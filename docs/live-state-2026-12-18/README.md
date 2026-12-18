# Live state files — 2026-12-18

Byte-identical copies of the live operator files behind
[`docs/backend-architecture-brief-2026-12-18.md`](../backend-architecture-brief-2026-12-18.md),
taken so an external reviewer can read the real configuration instead of only the brief.

Exported from the host (`/data/.hermes/`) on **2026-12-18 ~02:27 UTC (10:27 HKT)**.

| File | Live path | What it is |
|---|---|---|
| `config.yaml` | `/data/.hermes/config.yaml` | The complete live gateway/agent configuration: model routing (`model`, `delegation`, `auxiliary`, `fallback_providers`), the MCP server table (`mcp_servers`), memory providers, platform settings (Telegram), tool settings, cron defaults. 131 KB, heavily commented. |
| `SOUL.md` | `/data/.hermes/SOUL.md` | The always-on system prompt (persona + capability routing + request routing + continuity rules). Injected into every prompt. |
| `MEMORY.md` | `/data/.hermes/memories/MEMORY.md` | Always-on memory tier (routing index, standing decisions, environment facts). Injected into every prompt. |
| `USER.md` | `/data/.hermes/memories/USER.md` | Always-on user profile (who Chris is, style and taste calibration). Injected into every prompt. |
| `cron-jobs.json` | `/data/.hermes/cron/jobs.json` | The six scheduled jobs (schedule, prompt/script, model, delivery, last-run state). |

## Provenance

- Copies are verbatim — `cp` of the live files; `SHA256SUMS` in this folder matches both the
  copies here and the files on the host at export time.
- **No secrets**: `config.yaml` references credentials only by environment-variable name
  (`key_env: CUSTOM_PROVIDER_API_KEY` etc.); no API keys, tokens or passwords are present.
  (Checked with the same secret-shaped scan the Railway seed exporter uses.)
- These are a point-in-time snapshot, not a sync target. The deployment seed under
  `railway-runtime-seeds/` is separate and may lag the live state.
