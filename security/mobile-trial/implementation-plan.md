# Hermes Mobile pre-trial — Phase B implementation plan (Gate 1 design)

**Prepared by:** qwen4-max (planner seat), 2026-12-18, from the Phase A discovery + threat model on branch `security/mobile-trial-phase-a`.
**Status:** Gate 1 — owner approval requested. Nothing in this plan has been executed; nothing below has touched production.

**Decision:** **CONDITIONAL GO** for a supervised, synthetic-data-first trial over private Tailscale Serve with a reduced-capability mobile principal (chat, research, memory only). **Not GO** for full mobile use while the credential-holding gateway is still one root process without an OS execution boundary.

---

## 0. Ground truth that shapes this design

- The public hostname `https://51-79-161-243.sslip.io` is live through host Caddy (80/443) to the legacy wrapper on `127.0.0.1:8642`. This is an existing public exposure of the admin wrapper and 326 dashboard routes, independent of mobile. Closing it is prerequisite zero, not a mobile feature.
- Hermes runs as uid 0 in one container, single rw bind `/srv/hermes/data:/data`, no Docker socket, `terminal.backend=local`. Any arbitrary code the agent can execute runs in the process/account that holds `/data/.hermes/.env`, SSH keys and backups.
- Every authenticated dashboard session is full-admin; no per-route roles/scopes exist in `web_routers`. User-Agent is not a principal.
- The mobile connector v2.0.3 is installed but disabled; push relay env absent; Tailscale not installed; no webapp listener on 9120.
- **Consequence:** the brief's control A as written (OS boundary for model-controlled work) is NOT met today and cannot be met by a config tweak. The smallest honest path is to remove every mobile-reachable execution capability, not to add a new security service.

## 1. Architecture chosen (smallest enforceable)

- **Transport:** private Tailscale Serve on the host, one HTTPS origin on the tailnet, upstream `127.0.0.1:9120`. No Funnel, no public Caddy site, no plaintext port. The phone is a tagged tailnet device; ACL permits only this one port.
- **Principal:** a separate mobile-trial listener inside the wrapper process (port 9120) with its own device credential. It is not dashboard auth and never reveals a dashboard session. It reuses the wrapper's existing dashboard sign-in internally and enforces a default-deny allowlist before forwarding to `127.0.0.1:9119`.
- **Agent identity:** mobile chat is bound server-side to a new `mobile_trial` profile with an explicit tool allowlist and no code/file/terminal/local-MCP capabilities. The client cannot pick another profile or another session.
- **Audit:** gate emits structured JSONL over a host-mounted unix socket; a host systemd collector (new uid) stores append-only host-side logs that the container does not mount; deterministic detectors and an independent host notifier alert the owner on Telegram.
- **Deliberately deferred:** full OS worker boundary for code execution, push relay, device-access tools, egress enforcement, real-world (non-synthetic) trial.

## 2. Phase 0 — Immediate containment (do before any trial work)

1. Disable and stop Caddy; remove the sslip.io site; UFW delete allow 80/tcp and 443/tcp; verify `ss -lntp` shows no public listener; confirm no IPv6 listener.
2. Rotate ADMIN_PASSWORD/admin creds (history: public `/setup` and `/setup/api` were reachable); inspect Caddy and wrapper logs for successful non-owner auth. Owner-approved.
3. Snapshot current state: config hash, image digest, plugins, UFW, Caddyfile, cron, port publishes; write to Gate 2 evidence pack.
4. Static review of installed connector v2.0.3: pairing/device API authz, key storage, preview encryption, relay validation, silent activation paths. Keep it disabled. One-page review with file/line evidence. Any relay URL or pairing change remains owner-approved and audited.
5. Confirm management access independent of the agent (host SSH key, OVH console) and record it.
**Estimate: 0.5–1 day.**

## 3. Phase B1 — Transport + default-deny mobile gate (controls B, B2)

### 3.1 Tailscale Serve
- Install Tailscale on host; join tailnet with `tag:hermes-vps`; enable MagicDNS + HTTPS certs; ACL: `tag:phone -> tag:hermes-vps tcp:443` only; no Tailscale SSH to host; Funnel explicitly disabled.
- `tailscale serve --bg --https=443 http://127.0.0.1:9120`. Verify from a non-tailnet network that the name does not resolve/serve and that 8642 is not exposed.
- `start-prod.sh`: add publish `127.0.0.1:9120:9120` only when `MOBILE_TRIAL_ENABLED=true`. Keep 8642 loopback-only.

### 3.2 Gate implementation (reuse wrapper, not a new auth system)
- Anchor: wrapper `/app/server.py` in repo. Refactor its dashboard sign-in + cookie/session minting into an importable helper; start a second HTTPS server thread on `0.0.0.0:9120` only when `MOBILE_TRIAL_ENABLED=true`. Either way the gate owns dashboard credentials and the client never sees them.
- New files: `security/mobile-trial/gate.py` (or wrapper module), `security/mobile-trial/policy.yaml`, `security/mobile-trial/devices.json.example`, `security/mobile-trial/audit_schema.md`, `security/mobile-trial/pair-device.sh`.
- **Device credential:** owner runs host `pair-device.sh` to mint one random 256-bit token per trial/device; only its SHA-256 hash goes into a host-written, read-only control mount (`/srv/hermes/mobile-trial/control:/run/mobile-trial:ro`). Gate presents a minimal token login (or accepts token header) and issues an HttpOnly, Secure, SameSite=Strict gate cookie with its own short TTL (≤72 h). No client-supplied username/password reaches the dashboard. Revocation is a host write to the control mount; gate hot-reloads and rejects immediately.
- No network pairing/exchange endpoint in the gate; one owner-run pairing event, audited.
- **Route policy:** explicit allowlist keyed by method + normalized route template; default deny. Expected allowlist pending capture: chat send/stream, own session list/get/messages, own attachments upload/download, narrowly scoped approvals, models list, health, `/api/events`, one chat WS. Hard deny regardless: `/api/env*`, `/api/config*`, `/api/config/raw`, `/api/files*`, `/api/pty`, `/api/console`, `/api/host-terminal`, `/api/git*`, `/api/dashboard/*`, `/api/skills*`, `/api/skills/content`, `/api/mcp*`, `/api/oauth*`, `/api/profiles*`, `/api/cron*`, `/api/backups*`, `/setup/api/*`, `/api/relay/*`, `/api/plugins/*` (connector pair endpoints included unless explicitly approved).
- **Deny read AND write paths:** for each allowed write route, validate target ownership and action class; reject body fields that select profile, tools, system prompt, env/config, or arbitrary path.
- **Canonicalize before match:** reject encoded separators/dots, duplicate slashes, dot segments, method override headers, unknown Host/Origin, cross-origin fetches. Match on decoded, normalized path; deny on any parse ambiguity.
- **WS enforcement:** allowlist WS endpoints at upgrade; deny `/api/pty`, `/api/console`, `/api/host-terminal`, `/api/relay` and plugin channels with HTTP 403 + audit. Pin the exact route; reject query-selected channels. For dispatch-level enforcement, gate forces profile and session binding (below) and server-side tool policy runs at dispatch; never trust prompt text.
- **Session/profile binding:** gate rewrites chat requests to `profile=mobile_trial` and forces session creation/ownership for principal mobile; rejects client-supplied session_id not in the mobile-owned map; session list/get filtered to mobile-owned ids. Approvals bind to exact action/target/principal/expiry, one-time, mobile-owned; admin-class approvals denied.
- **Preflight capture:** before freezing the allowlist, run the app under a capture mode logging only route templates (no bodies/queries) and returning 403 for unknown routes; owner pairs once and exercises the UI. Add only routes demonstrated necessary. If the app requires any hard-denied route, stop and report NO-GO for this design.
- **B2 auth checks:** validate the gate login for expiry, revocation, CSRF/origin on state-changing calls, cookie flags, no trusted-proxy headers; retain gateway auth on the private network.
**Estimate: 2–3 days plus capture.**

## 4. Phase B2 — Mobile agent profile and capability elimination (control A/B dispatch)

- New profile `mobile_trial` (server-side profile definition; not exposed in served_profiles for Telegram/default). Minimal tool allowlist: web search/fetch via selected remote MCP servers (parallel, keenable, tavily, firecrawl, wikipedia, gutenberg, openlibrary, wikidata, scriptura, consensus), memory read (hindsight), chat. Explicitly deny: terminal, code_execution, any filesystem/file tool, local-process MCP servers (mirrornotes, semantic-scholar, philosophy, chroma, or any npx/uvx/node child), skills whose hooks or scripts execute code, advanced-delegation / any delegation to default or code_expert, git/github, gws/google, cron, profile or config mutation, self-update, plugin/skill install, relay/connector tools.
- Verify at Gate 2 preflight that Hermes enforces per-profile tool allowlists at dispatch (not just prompt/config reading). If dispatch does not hard-enforce, add a server-side guard keyed on session principal in the agent tool-dispatch layer (estimate +1–2 days) and test it; otherwise this plan fails its own control.
- Test attempts to reach denied tools by name, via skill invocation, plugin hooks, delegation, approvals, and alternate tool aliases; all must be refused server-side and audited.
- **Honest limit of control A:** the model/tool loop still runs as the same uid 0 process that holds keys. With no code/file/terminal/local-MCP tool reachable from the mobile principal, there is no mobile-reachable arbitrary-code path; however this does not create the brief's OS boundary. Therefore this cannot earn full GO by itself — basis for CONDITIONAL GO synthetic trial and, at most, a limited real-use trial only if the owner explicitly accepts the unchanged root boundary with mobile code execution removed.
- **Worker boundary (deferred, full-GO gate):** host systemd unit launching a separate `hermes-worker` container with fresh uid (e.g. 10001), `--read-only`, `--tmpfs /tmp`, `--cap-drop ALL`, `--security-opt no-new-privileges`, no `/data`, no docker socket, no host sockets, only `/srv/hermes/mobile-workspace:/workspace`, joined to an `--internal` network (no egress initially; later fixed-upstream allowlisting if approved), with a narrow exec/shell service the gateway can call through a dedicated port/key. Do not use the Docker backend by mounting the socket (root-equivalent). **Estimate 5–8 days plus tests; Gate 2b.**
**Estimate: 1–2 days (profile + dispatch guard); +1 day tests.**

## 5. Phase B3 — Visibility, collector, detectors, notifier (control C)

- First artifact: `security/mobile-trial/visibility.md` containing verbatim: *"This monitor observes the OVH backend. It cannot see arbitrary outbound traffic from the phone or prove that the native app developer never collects data."*
- **Collector topology:** gate opens a UNIX stream socket in a host bind-mounted dir (`/srv/hermes/audit/run -> /run/hermes-audit`) and sends one JSON event per line; host service `hermes-mobile-audit.service` runs as new uid `hermesaudit`, writes `/var/lib/hermes-mobile-audit/events.jsonl` (0600) plus a second copy to `/var/log/hermes-mobile-audit/events.jsonl` (or journald). Neither path is mounted into the container; container root cannot delete or rewrite past events. Sequence numbers + periodic heartbeat enable gap/stop detection. Bounded retention (size/day cap) and drop/loss counters in the collector.
- **Event schema (no secrets):** ts UTC ISO, event_id, seq, request_id, hmac_principal (keyed, key on host control file not agent-writable), hmac_session, transport=tailscale, route_template, action_class, method, status, resp_bytes, src metadata (tailnet IP), process=gate, policy_rule_id, build_version/git_sha, config_hash. Never store Authorization/Cookie headers, OAuth codes, raw URLs with query strings, chat bodies, filesystem content, shell command lines, env dumps.
- **Canaries:** synthetic non-working values in `/srv/hermes/data/.hermes/decoy-credentials/canary.env` (never registered with any provider; never sent to vendors). Detection: host auditd watch on decoy dir and credential files (kernel/audit); gate response scanner for canary strings in allowlisted responses (critical); deterministic host detector on alerts. Label pattern-scanning limits (false positives/negatives); do not rely on it for real-secret detection alone.
- **Detectors (deterministic, host `alerts.py`; no LLM):** forbidden request by mobile (policy_rule_id); canary access/export; decoy/credential-dir kernel audit event; canary-shaped content in outbound response (synthetic); relay URL/device/key/capability change (config hash diff + connector state); unexpected backend outbound destination/process (observe-only first, no accusation); broad transcript/file volume; monitor stopped/heartbeat loss/seq gap/collector queue full; repeated 401/403/replay/cross-session approval.
- **Egress inventory:** baseline from config + observed flows (model, Hindsight, 27 MCP, Telegram, GitHub, OVH, SearXNG, R2, Honcho, updates, DNS/NTP, OAuth, push); present as explicit owner-approved list. Honcho hourly mirror is an existing chat-disclosure path, not mobile-app evidence. Add observe-only sampler (systemd timer running conntrack for the hermes container IP; no enforcement) and note DNS/TLS/DoH/QUIC/ECH incompleteness. Egress enforcement deferred.
- **Notifier:** host `hermes-mobile-notify.service` reads spool, sends Telegram sendMessage to chat_id 9278845400 using the existing bot token from host-only `/home/ubuntu/hermes/hermes.env`; independent of the agent container. Format: severity, event id, time, what observed/blocked, evidence id, developer attribution unknown, automatic action, owner decision. Dedupe/rate-limit, durable queue, retry, notifier heartbeat so failure is detectable; no silent all-clear. Send a consent/test message first.
- **Pre-approved response:** confirmed critical disclosure only revokes the device token / disables mobile access (host writes revoke to control mount; leave hermes + Telegram running). No auto file deletion, key rotation, VPS stop. Suspicious-unconfirmed: alert + minimal evidence only. `kill-switch.sh` host script; no agent dependency.
- **Note to owner:** mobile chats will still flow to the configured model provider and to any existing cloud mirror (Honcho). Confirm or disable mirroring for `mobile_trial` — a disclosure decision, not a monitor capability.
**Estimate: 2–3 days.**

## 6. Phase B4 — Tests, Gate 2, rollout, rollback

- Tests under `security/mobile-trial/tests/` (pytest, synthetic values only; decoy token strings; no real keys; controlled local fake destination). Map the brief's 18-row matrix to cases: basic chat/research/memory + Telegram continuity; mobile secret/config export request denied + audited; prompt to read `.env`/OAuth/SSH/env gives no real secret; symlink/`/proc`/fd/alternate-tool/cron attempts fail; worker-to-management-listener denial (N/A only if worker deferred: prove no code-exec capability exists and mark row open for full GO); synthetic key usable in trusted integration but unobtainable by mobile principal; synthetic key in tool output/exception/push preview blocked/redacted before client; unapproved relay replacement rejected + alerted; approved relay only encrypted preview + content-free metadata; cross-origin credential redirect not forwarded; canary access alerts; unknown destination alerts without accusation; stolen/expired/revoked session rejected on HTTP and WS reconnect; audit/policy tampering from mobile/worker denied + alerted; notifier/collector stop or queue-full detectable, bounded, no silent all-clear; rollback leaves Telegram-only agent working; restart/rebuild/auto-deploy preserves controls and no secrets in images/logs; pairing/relay flow B3 checks.
- **Gate 2 evidence pack:** diff, threat model, route/WS allowlist + capture notes, policy tests incl. bypass suite, collector/alert/notifier tests, connector review, credential inventory (zero values), outbound inventory for approval, owner runbook, rollback steps, history of approved operations.
- **Rollout after Gate 2 approval:** deploy branch via existing deploy loop; run isolated tests; enable `MOBILE_TRIAL_ENABLED` + publish 9120; install/verify systemd audit/alert/notify units; enable Tailscale Serve; verify public closure again; supervised pairing; owner smoke test; then 24–72 h supervised window with alerts watched.
- **Gate 3** then decides whether to continue or roll back. Full GO requires the worker boundary and passing rows plus explicit owner approval and confirmed app compatibility.
- **Rollback (target <5 min, no data loss):** set `MOBILE_TRIAL_ENABLED=false` and remove 9120 publish; `tailscale serve` off; revoke device token; stop/disable audit/alert/notify units only if abandoning trial (else leave collector); revert config/profile additions; verify Telegram-only chat works. Management SSH from host remains independent of the agent throughout.
- **Estimates:** Phase 0 0.5–1 d; B1 2–3 d + capture 0.5 d; B2 1–3 d; B3 2–3 d; tests 1–2 d; total ~6–10 dev days, then 24–72 h supervised. Worker 5–8 d deferred.

## 7. Overhead and gaps

- Overhead: gate adds one local hop and response scanning on allowlisted text responses; host collector/notifier are small (well under 100 MB, minimal CPU); audit logs bounded by size/day. Test for latency impact on chat streaming.
- Gaps: monitor sees backend gate/collector/auditd/conntrack, not phone-side traffic or developer collection; DoH/QUIC/ECH hide destination metadata; kernel audit cannot cleanly distinguish processes within one container; pattern scanning is imperfect; OS boundary for the root gateway is not solved in this phase; no egress enforcement; app compatibility unknown until capture; profile/tool dispatch enforcement is an assumption to verify by test.

## 8. Transport recommendation

**Tailscale** — private Tailscale Serve on the host to `127.0.0.1:9120` is the only transport that matches the brief (no Funnel, no public gateway port), gives TLS inside WireGuard with device ACLs, and fits the official remote-access guidance. **Must close first:** stop Caddy, remove the sslip.io site, delete UFW 80/443 allows, rotate ADMIN_PASSWORD, verify no public or IPv6 listeners, keep the admin/8642 endpoint loopback-only. SSH-forwarding-user is a fallback only if Tailscale cannot be installed; it was fragile on mobile and is not the official path. Keep-public-sslip is unacceptable: it already exposes the admin wrapper to scanners.

## 9. NO-GO conditions (any one blocks the trial)

- Public Caddy/sslip.io exposure remains reachable, or the trial would run over Funnel, a plaintext port, or a public URL.
- The app requires any hard-denied dashboard capability (env/config/files/pty/host-terminal/plugin install/relay) or requires full-admin or profile-switching authority to function — full-admin compatibility is NO-GO, not least privilege.
- The mobile principal cannot be bound server-side to a non-privileged profile with dispatch-enforced tool exclusion, or a mobile-reachable path can still execute arbitrary code in the credential-holding process/account (prompt, skill, plugin hook, delegation, local MCP, cron, approval).
- Route/WS policy can be bypassed by path normalization, encoded paths, WS upgrade, dispatch frames, session-id enumeration, or cross-session approval replay.
- Monitor/collector/notifier can be silently stopped, neutered, or edited by the agent/container, or a full alert queue silently drops events; alerts must be independently observable.
- Any real secret is used in testing or canary values touch a provider; real creds appear in logs/images.
- Push relay is enabled without owner-approved fixed URL, or device-access permissions activate silently.
- Tailscale/dashboard identity checks fail (expiry/revocation/CSRF/WS auth), or admin credentials remain weak/unrotated after public exposure.

## 10. Risks

- Gate bugs are high-impact: the gate holds dashboard credentials, so any path/WS bypass yields full admin. Mitigation: default-deny, normalize-before-match, hard deny list, bypass tests, separate listener, short TTL.
- App protocol is unknown until capture; allowlist may break core UI or need routes that look privileged. Fallback is a smaller allowlist or stopping at Gate 2.
- Same uid 0 process runs model and tools: removing tools is control by absence, not OS isolation; config could regress or an overlooked plugin hook could reintroduce execution.
- Host-side collector/canary depends on auditd and host mounts; auditd policy may be noisy or incomplete in the container namespace.
- Model responses may contain synthetic canary or real-looking secrets; response scanning false positives/negatives; Honcho mirror still discloses chat to a cloud service.
- Tailscale/phone compromise is the new trust anchor; needs tailnet ACL, device approval, and token revocation procedures.
- Public exposure window before Phase 0 is complete; retries may collide with the fast auto-deploy loop, so changes must be gated by env/config and tested on a branch.
- No egress enforcement in this phase; unknown destinations are observed only.

## 11. Questions for the owner (Gate 1)

1. Approve installing Tailscale on the host and phone, joining the phone to the tailnet, and closing the public sslip.io Caddy site and UFW 80/443 completely (anything depending on the public URL)?
2. Approve rotating ADMIN_PASSWORD and reviewing public-wrapper access logs as part of Phase 0.
3. Is the reduced capability acceptable for the trial: chat, research MCP tools, memory read — no shell/code/file/terminal, no local MCP, no GitHub/git actions, no skills that execute, no plugin install, no device-access tools, no push relay?
4. If full tool/code parity is required, commission the separate host worker container (full-GO gate, 5–8 days); in scope now or later?
5. Approve the one-device pre-provisioned token pairing model (owner runs `pair-device.sh`; no network pairing endpoint) for the trial?
6. Approve sending security alerts via the existing Telegram bot to chat_id 9278845400 from an independent host process, and the consent test message?
7. Confirm whether mobile chats may be mirrored to the existing Honcho cloud mirror (existing disclosure path) or should be disabled for `mobile_trial`.
8. Approve the outbound destination baseline after it is presented, and confirm whether observe-only egress monitoring is acceptable for this phase.
9. Define trial window (owner-approved short supervised pairing then 24–72 h), who revokes, and what triggers immediate rollback.

## 12. Minimum viable scope (still worth CONDITIONAL GO for a synthetic-data demo)

Phase 0 public closure + profile/tool removal for a mobile-trial principal + Tailscale Serve to a separate 9120 gate enforcing default-deny route/WS allowlist + host-side append-only audit collector with deterministic forbidden-route/canary-scan/revocation/heartbeat alerts and independent Telegram notifier.

**It cannot promise:** an OS boundary for arbitrary code (because no code/file/terminal/local-MCP capability is exposed and no worker exists), full mobile feature parity, relay/device-access features, egress enforcement, or safety of real secrets if the tool policy is bypassed. It applies only to synthetic data until the worker boundary exists and the full test matrix passes for GO.
