# SOUL.md and memory — identity vs facts (official guidance)

Indexed from the official Hermes docs (latest development). SOUL and memory are **separate systems that never feed each other**. Editing SOUL won't populate memory; memory entries won't change the persona.

## The core distinction

- **SOUL.md = who the agent IS** — personality, core values, attitude, taste, tone, and how it handles uncertainty, disagreement, and ambiguity. Slot #1 of the system prompt (the identity). User-edited; follows the agent everywhere.
- **USER.md = who the USER is** — name, role, preferences, communication style. Agent-maintained via the `memory` tool.
- **MEMORY.md = what the agent has LEARNED** — environment facts, conventions, tool quirks, lessons. Agent-maintained via the `memory` tool.
- **AGENTS.md / .hermes.md = what the PROJECT needs** — architecture, commands, paths, repo workflows.

Chris's framing (2026-12-10): SOUL is what makes the agent attuned to him — personality, honesty, trustworthiness, reliability, consistency. Memory alone is factual recall and cannot make the agent a friend; a supermarket seller remembers a customer but is never their friend. Relationship and voice live in SOUL; facts live in memory.

## What goes in SOUL.md

Durable voice and identity: tone, communication style, level of directness, default interaction style, what to avoid stylistically, how to handle uncertainty/disagreement/ambiguity, and core values (honesty, consistency).

NOT: one-off project instructions, file paths, repo conventions, temporary workflow (those go to AGENTS.md); factual user preferences (those go to memory). A good SOUL is stable across contexts, broad enough for many conversations, specific enough to shape the voice, and focused on communication/identity rather than task instructions.

## Key mechanics

- SOUL.md loads only from `HERMES_HOME` (`~/.hermes/SOUL.md`), never the working directory; seeded if absent; existing files never overwritten; injected verbatim into slot #1 after security scanning + truncation; empty/unreadable falls back to the built-in identity. It is not duplicated in the context-files section.
- Memory (`MEMORY.md` 2,200 chars; `USER.md` 1,375 chars) lives in `~/.hermes/memories/`, injected as a **frozen snapshot** at session start — mid-session writes persist to disk but appear in the prompt only next session. The agent writes via the `memory` tool (add/patch/remove; no `replace`). No auto-compact: an overflow errors, so make room then retry.
- To pick up SOUL/memory edits in a running gateway session without a reset: `hermes sessions refresh-prompts`.

## External memory providers (plugin-backed)

Built-in MEMORY.md/USER.md stay active regardless; exactly ONE external provider is active at a time via `memory.provider`. The provider is a plugin, not just an SDK install — `pip install <sdk>` alone wires nothing.

**Enable (one command, non-interactive):**

```bash
hermes plugins install honcho --yes-deps --enable
```

This installs the catalog-pinned plugin, resolves its Python deps, and sets `memory.provider` (that is what `--enable` does). Without `--enable`, set it with `hermes memory setup` or `hermes config set memory.provider <name>`. Toggle later with `hermes honcho enable|disable` (vendor CLI) or `hermes memory off`.

**Verify in this order — each answers a different question:**

1. `hermes memory status` — configured AND loadable (`Plugin: installed ✓`, `Status: available ✓`, active mark).
2. `hermes <vendor> status` — the plugin's own AUTHENTICATED probe. For honcho it prints host/auth/peers plus `Connection OK` or `No peer data yet`.
3. Do not hand-probe the vendor REST API to validate a key: guessed paths answer 405/404 regardless of auth, so they cannot distinguish a bad key from a wrong path.

**Credential resolution (honcho):** `honcho.json` `hosts.<host>.apiKey` wins; else the `HONCHO_API_KEY` env var (`get_secret` fallback in the plugin's `client.py`). With the env fallback confirmed in source, keep the key in `.env` only — do not duplicate it into honcho.json.

**Host config:** `$HERMES_HOME/honcho.json`:

```json
{"hosts": {"hermes": {"enabled": true, "aiPeer": "hermes", "peerName": "<user>", "workspace": "hermes", "pinUserPeer": true}}}
```

`pinUserPeer: true` collapses every gateway runtime user into the one configured peer — correct for a single-user bot; otherwise map per-account peers with `hermes honcho peers map`.

**Restart requirement — config vs SDK (corrected 2026-12-11, reviewer-verified).** Two things resolve at different times:

- *Config and key* are re-read at per-message agent init, so honcho.json/config changes apply next turn. But `.env` is read at process start: a key added after boot is absent from the live gateway env. Check names only — `tr '\0' '\n' < /proc/<gateway-pid>/environ | grep -o '^HONCHO_API_KEY'`.
- *SDK importability is fixed at process boot.* The gateway activates its dependency generation (`installs/<id>/facts.json` → `environments/<gen>/venv` site-packages) once at startup; per-message agent creation does NOT re-run it. Installing the provider mid-process lands `honcho-ai` in a NEW generation the running gateway never adopts. Symptom in `agent.log`: `Memory provider 'honcho' registered (4 tools)` then every turn `Honcho background session init failed: honcho-ai is required`. Turns still complete (graceful degradation, bounded ~5s first-turn wait) but recall/sync are dead until restart.

**CLI status is a false positive for gateway readiness.** Each `hermes honcho status` call is a fresh process that adopts the latest generation, so it passes while the long-running gateway fails. Verify the GATEWAY itself in `agent.log` on a real message turn: `Honcho session '<session-id>' created` with NO `honcho-ai is required` warning.

**Restart path on Railway.** The terminal guard blocks `hermes gateway restart` from inside the gateway (SIGTERM would kill the command mid-execution). Use the Railway MCP `restart_service` — external, survives the container kill. `facts.json` and the generation venv are volume-resident, so the new process adopts the SDK automatically; no `pm repair` needed. An in-flight turn is cut and boot auto-resume recovers it (`gateway-restart-recovery.md`).

**Legacy-migration upload trap.** Writing honcho.json WITHOUT `schemaVersion` makes the gateway's legacy migration stamp `memoryFilesUploaded: "before-schema-2"` on the first turn — assuming a pre-existing install already uploaded — permanently suppressing the disclosed one-time MEMORY.md/USER.md/SOUL.md upload. To get the upload, remove that marker before the first post-restart session; a successful upload re-stamps it with the date and logs `Uploaded MEMORY.md to Honcho ... (user peer)`.

**Live defaults vs docs.** Dialectic runs every 2 turns at reasoning level `medium` (the docs table's `low` is stale); `autoRecall` defaults true. Cost knobs: `dialecticReasoningLevel: "low"` or `dialecticCadence: 5`.

**Reading the key from `.env` in code:** parse with `startswith`/`split('=', 1)`, never a regex — the outbound secret scrubber can rewrite regex groups in tool arguments (`(.+)` arrives as `***`) and the cell dies on `multiple repeat` at compile time.

**Railway persistence:** plugin dir, honcho.json and config live on the volume (`$HERMES_HOME`) and survive redeploys. Plugin deps install into the volume uv cache (`$HERMES_HOME/cache/uv/...`); if an image rebuild loses the import path, `hermes pm repair` restores the PM-managed provider environment.

**Disclose before enabling (honcho):** conversation turns, derived conclusions and peer/session ids go to `api.honcho.dev` (or the configured `base_url`); the first run per profile uploads MEMORY.md, USER.md and SOUL.md once; session scopes are named after the chat's git repo folder + short hostname. Secrets are scrubbed before any provider write, but repository folder names are not.

## Authoritative docs (index)

- Which File Does What (master map): https://hermes-agent.nousresearch.com/docs/user-guide/which-file-does-what
- Personality & SOUL.md: https://hermes-agent.nousresearch.com/docs/user-guide/features/personality
- Use SOUL.md with Hermes (guide): https://hermes-agent.nousresearch.com/docs/guides/use-soul-with-hermes
- Persistent Memory: https://hermes-agent.nousresearch.com/docs/user-guide/features/memory
- Context Files: https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files
- Prompt Assembly (developer, slot ordering): https://hermes-agent.nousresearch.com/docs/developer-guide/prompt-assembly
- soul-finder plugin (build/audit a SOUL): https://hermes-agent.nousresearch.com/docs/plugins/soul-finder
- Full docs index: https://hermes-agent.nousresearch.com/docs/llms.txt

## Editing rule

Change how the agent talks/is → edit SOUL.md (live, then mirror to `railway-runtime-seeds/SOUL.md` for durability — see `profile-generalization-and-mirroring.md`). Remember a fact → `memory` tool. Project rules → AGENTS.md. Temporary mode shift → `/personality`.
