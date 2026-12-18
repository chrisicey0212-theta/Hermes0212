# Hermes Mobile pre-trial — threat model (Phase A)

**Date:** 2026-12-18 · **Applies to:** OVH host `vps-e6603172`, repo `Hermes0212` @ `e16f490`, single user (Chris)

## 1. Assets in scope

| Asset | Where | Why it matters |
|---|---|---|
| Provider + service API keys (41 names in `/data/.hermes/.env`) | `/data/.hermes/.env` 0600 root | spend, account takeover, data access at many vendors |
| OAuth/token stores, R2 credentials, SSH keys, deploy key | `/data/.hermes/credentials*`, `/data/.ssh`, host `~/.ssh` | persistence, infrastructure control |
| Gateway/dashboard session material | wrapper HMAC secret, dashboard session cookie, `X-Hermes-Session-Token` | full admin plane (326 routes) incl. shell |
| Architecture: config, MCP server list, skills, memory, `SOUL/MEMORY/USER` | `/data/.hermes/` | what Chris wants kept from the app developer |
| Agent capability itself | gateway ≠ shell via `/api/pty`, `/api/console`, `/api/host-terminal`; agent tools run as root | full host control via the agent |
| Message content | sessions in `state.db`, conversation logs | Chris accepts its exposure via the app; still not to be sent to third parties by the backend |

## 2. Adversaries and what they can do

A1. **An authenticated mobile client** (official app) probing configuration, environment, filesystem, export, diagnostic, terminal or admin endpoints.
→ Realistic: the app is a thin dashboard client; any endpoint it can call, a modified client or a malicious page holding a session can call. Auth = one cookie for everything.

A2. **A stolen mobile session / token** or a compromised phone.
→ Session replay against the wrapper; the 7-day cookie; no per-endpoint scope; no device binding today.

A3. **Model/agent/tool execution reaching credentials** (prompt injection via fetched pages, a skill instruction, an MCP response, cron prompt, subagent).
→ The agent runs as root in the same container and filesystem as `.env`; terminal/execute_code/files tools can read it.

A4. **Accidental disclosure** — exceptions, logs, WebSocket events, push payloads, backups, diagnostics exports containing secrets.

A5. **New or changed outbound flows** — a newly added MCP server, relay URL, plugin, cron job, or model `base_url` sending data to an unapproved destination.

A6. **Loss/tampering of monitoring and alert path** — the monitor itself edited by the agent or disabled by the mobile session.

## 3. Trust boundaries and explicit limits

- **A phone app necessarily sees the plaintext it displays.** Once content is on the phone, OVH cannot observe later phone→third-party transmissions. This system cannot prove "the app developer never collects data"; it can only prove what the backend served and to whom.
- **A hostile process with unrestricted access to the credential-consuming runtime can read its secrets in memory.** A vault/mount does not fix a same-UID trust boundary. Without a separate execution identity/no-credential boundary, "secrets inaccessible" cannot be claimed.
- **OVH host-root / kernel compromise / malicious trusted runtime** are out of scope.
- **Backend alerts are evidence, not attribution.** An unexpected connection is not proof of developer misconduct; "no alerts" does not mean "no collection".
- **Public surface:** today the wrapper answers on `https://51-79-161-243.sslip.io` (80/443 open, Caddy). Anything on the internet can reach `/health` and `/setup/login`; the rest is behind the cookie gate.

## 4. Threats specific to the trial

| # | Threat | Actor | Existing mitigation (as found) | Gap |
|---|---|---|---|---|
| T1 | Mobile session calls `/api/env/reveal` or `/api/mcp/servers`, `/api/skills` | A1/A2 | none — any authenticated cookie may | no capability policy, no scope |
| T2 | Mobile session opens `/api/pty`, `/api/console`, `/api/host-terminal` → shell | A1/A2 | none | shell = full host control |
| T3 | Session cookie lifted from phone (7-day, no revoke UI) | A2 | invalidated by process restart (secret regenerated) | no per-device revoke, no short TTL, no binding |
| T4 | Prompt injection makes agent read `.env` or call env/reveal, tool returns key | A3 | none in backend (prompt hints only) | same-UID, no OS boundary |
| T5 | Secret leaks in a response/exception/log/WebSocket/push payload | A3/A4 | tool-result-slim, redaction (not verified for this path) | no response-side secret detector |
| T6 | Plugin/mobile-connector exposes device tools (contacts/health/location) | A1 | plugin disabled | must stay off unless explicitly approved |
| T7 | Unapproved outbound egress (new MCP/relay/model URL) | A5 | none continuous; privacy_guard every 5 min (ad hoc) | no baseline allow-list or detector |
| T8 | Monitor disabled/edited by agent or mobile session | A6 | none | monitor not outside the agent's writable tree / not root-only |
| T9 | Audit log becomes its own leak (stores headers, tokens, paths) | — | none | no schema/data-minimisation rules |
| T10 | Public wrapper reachable (sslip.io) — bots + anyone with the URL | external | password; no rate limit observed | `PasswordAuthentication yes` on SSH; no fail2ban evidence |
| T11 | Auto-deploy from `main` (1 min) — an unreviewed merge changes production | — | review gates | deploy happens at merge; no branch protection evidence |

## 5. What the brief requires us to protect (mapping to the plan)

Mandatory control A: separate secret-consuming authority from untrusted execution — an OS boundary (separate UID/container, no `/data`, no `.env`, no docker socket, no host mounts, no ambient sudo) for model-controlled/terminal/code-exec/MCP work; secrets only in the trusted consumer; a narrow credential-injection proxy if needed. **If arbitrary code from the mobile-reachable path can still reach the credential-holding identity → NO-GO** for secret isolation.
Mandatory control B: a **server-enforced, default-deny mobile principal**: allow chat/session ops/attachments/approvals/approved routines; deny env/secret/config export, arbitrary path reads, shell, plugin/skill install, auth change, diagnostics export, config writes; scope applies to HTTP + WebSocket + dispatch; approvals bound to exact action/principal/expiry; no admin promotion through chat.
Mandatory control C: backend evidence — protected collector outside agent control, minimised event schema, deterministic detectors (incl. canary, response secret detection, new relay/device, unexpected egress, monitor tamper), independent notifier to Telegram, bounded queues, no LLM-decided alerting; `visibility.md` stating the monitor cannot see phone-side behaviour.

## 6. Out of scope / assumed acceptable

- Message content passing through the phone app (Chris: acceptable — "I do not mind developer read the file or msg pass through").
- Telegram seeing message content (it is the always-on channel).
- Model provider seeing prompts (by design; QwenCloud + 27 MCP hosts).
- Honcho hourly chat mirror and R2 backup (existing flows) — to be recorded, not silently changed.
- OVH provider-level access to the disk.
