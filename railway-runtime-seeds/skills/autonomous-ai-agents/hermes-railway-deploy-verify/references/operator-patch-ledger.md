# Operator patch ledger — re-apply deliberately on every upstream absorb

Our `main` shares no history with `NousResearch/hermes-agent`, so an absorb is a **tree-level
3-way merge**, not a git merge. Base = the pin we were on, theirs = the upstream ref we absorb,
ours = our main. After the bulk take-theirs, core should differ from upstream in **exactly the
files below** — any extra divergence is accidental drift and must be explained before commit.

Pin at the time of writing: `railway-source.json` ref `main`, commit
`9c2fd4d5c0dd36e9c31ede2bb1bae7f05b1bb132`, version `1.0.2+main.9c2fd4d5`;
`Dockerfile ARG HERMES_REF=main`. Absorbed via PR #20 (merge `19434093fc37`).

## The 12 divergent core files

| File | Operator patch | Origin |
|---|---|---|
| `agent/model_metadata.py` | `"qwen4-max": 1_000_000` in `DEFAULT_CONTEXT_LENGTHS` — the `"qwen": 131072` catch-all otherwise caps it | PR #18 |
| `hermes_cli/web_server_dashboard.py` | `_dashboard_plugin_entry` defaults `dist/index.js` only when the file exists; presence check so `entry: ""` means no bundle | PR #19 |
| `web/src/lib/api.ts` | `PluginManifestResponse.entry?: string \| null` (file is at a 2481-line health cap — may only shrink) | PR #19 |
| `web/src/plugins/types.ts` | `PluginManifest.entry?: string \| null` | PR #19 |
| `web/src/plugins/usePlugins.ts` | skip script injection when no entry; loading budget counts only manifests that have a bundle | PR #19 |
| `web/src/plugins/usePlugins.profile.test.tsx` | the two regression tests for the above | PR #19 |
| `gateway/session_authority.py` | pause-notice `stale_generation` handling (also changed upstream — 3-way merge) | PR #17 |
| `gateway/session_ingress.py` | `_SELF_CLEARING_PAUSES` + `live.pause_notified` latch in `pause_notice` (also changed upstream — 3-way merge) | PR #17 |
| `gateway/run_startup.py` | boot reminder task (`remind_paused_routes`, once per boot) | PR #17 |
| `gateway/session_unattended_unknown.py` | `remind_paused_routes` — calls latch-free `pause_notice_text(live, 'unknown_execution')` | PR #17 |
| `agent/replay_cleanup.py` | handles list-shaped confirmation text blocks | operator |
| `pm/extras.py` | the `data` extra: numpy/pandas/polars/pyarrow/duckdb/matplotlib/seaborn/kaleido/plotly | operator |

## Invariants to re-verify after every absorb

- **Latch semantics:** `pause_notice` on one session with reason `stale_generation` emits once
  (3 calls → 1 emission); `unknown_execution` emits every time by design. Never add
  `unknown_execution` to `_SELF_CLEARING_PAUSES` — that silences paused-chat recovery.
- **`pm/extras.py` `data` extra survives** — `build_hermes_image.py` EXTRAS bakes it and
  `verify_data_analysis_stack()` gates the build on it.
- **`uv.lock` stays additive.** Never take upstream's wholesale: it drops operator exact pins,
  cryptography/Pillow overrides and the data extra. The `main` absorb added only `hypothesis`
  and `sortedcontainers` (dev group, 0 removals).
- **Packaging:** `pyproject [tool.setuptools.packages.find]` must cover any new upstream package
  tree (e.g. `tools.*` covers `tools/builtin/files`), and both `__init__.py` levels must exist.
- **Pin shape:** keep `ref=main` + a 40-hex commit. A tag-shaped ref activates
  `expected_sqlite` / `base_version` assertions calibrated for tagged releases.
- **Protected paths untouched:** `Dockerfile` (apart from the `ARG` line), `server.py`,
  `start.sh`, `railway-runtime-seeds/`, `railway_tests/`, `template_helpers/`, operator tests.
  `.github/workflows/` holds only `railway-validation.yml`.
- **23 wrapper `TEMPLATE_IMPORTS`** in `template_helpers/build_hermes_image.py` all import.

## Known environmental test failures (NOT absorb-caused)

- `tests/agent/test_vault_key_storage.py` — collection error, `ModuleNotFoundError: keyring`.
  Opt-in extra, not core; runtime import is guarded. Do not add keyring to core deps.
- `tests/agent/test_anthropic_client_redirects.py::test_trailing_dot_host_is_a_different_origin`
  — `APIConnectionError`, network egress.
- `tests/hermes_cli/test_web_server.py` — 4 update/onboarding failures reproduce on clean base.
- Two flaky-under-load at 48 workers: `test_sequential_tool_calls_run_without_delay`,
  `test_routing_delegation_provider_bundle` (2s wait). Both pass on retry.

Always attribute by comparing against a clean base worktree, never by assumption.
