# Hermes Mobile pre-trial — Phase A discovery (read-only)

**Date:** 2026-12-18, 13:45–14:15 UTC (21:45–22:15 HKT)
**Scope:** live private fork `chrisicey0212-theta/Hermes0212` @ `e16f490` (deployed `/health git_sha` = `e16f49026bdd…`), OVH host `vps-e6603172`.
**Method:** read-only. Every value below was read from the live host/container on this date; where a claim comes from the supplied architecture brief and could not be re-verified, it is marked *(brief only)*. No secret value appears in this file.

---

## 0. Headline findings (what changes the brief's assumptions)

1. **There IS a public HTTPS surface today** — the brief says "loopback-only … no public HTTPS endpoint". In fact:
   - Caddy (systemd, active) serves `51-79-161-243.sslip.io` on host `*:80` and `*:443` → `reverse_proxy 127.0.0.1:8642`.
   - UFW allows 80/tcp and 443/tcp from anywhere.
   - From the public URL: `GET /health` → **200** (no auth); `/api/health`, `/setup/api/status`, `/api/skills`, `/api/mcp/servers`, `/api/env`, `/api/config/raw`, `/api/sessions` → **401**.
   - Caddy's log already shows internet scanners hitting this host (e.g. `/.svn/wc.db`), i.e. it is publicly known/reachable.
   - This must be decided on explicitly before pairing: keep as the "Direct" route (strong gate, but publicly reachable), close it, or replace with a private route (Tailscale — not installed).
2. **The 8642 listener is the legacy Railway admin wrapper `/app/server.py`, not the gateway API** — it exposes `/setup/*` management API + reverse-proxies the native dashboard 9119. One cookie gate (`hermes_auth`, HMAC, 7 days) guards everything except `/health`, `/setup/login`, `/logout`. Any logged-in session = the full 326-route dashboard API (incl. `/api/env/reveal`, `/api/mcp/servers`, `/api/skills`, `/api/pty`, `/api/console`, `/api/files/*`).
3. **Mobile-facing Webapp is OFF**: `webapp.enabled: false` (and its config `port` is 9119, i.e. same as the dashboard — enabling it moves the gateway listener onto that port; `webapp_owns_dashboard_port()` in `server.py`). No 9120 listener exists in the container (`/proc/net/tcp`: 8642 wrapper, 9119 dashboard, 9177 Hindsight).
4. **`hermes-mobile-app-connector` v2.0.3 is installed but disabled** (`plugins.disabled`). Its dashboard API routes exist in code only (`/api/plugins/hermes-mobile-app-connector/{pair,sessions/silent,setup,devices/…}`); no `HERMES_MOBILE_PUSH_RELAY_URL` / `HERMES_MOBILE_PUSH_INSTALL_KEY` are set (absent from `/data/.hermes/.env` keys). Push relay is not configured.
5. **Everything runs as root in one container** (gateway, dashboard, Hindsight, all MCP subprocesses, agent shell). One bind mount `/srv/hermes/data → /data` (rw). No `docker.sock`, no host PID ns, `privileged=false`, `capadd=[]`, `capdrop=[]`, `securityOpt=[]`, `ReadonlyRootfs=false`. Credential files are root 0600 in the same filesystem the agent's tools read.
6. **SSH is password-enabled** on host port 22 (`PasswordAuthentication yes`, `PermitRootLogin without-password`, pubkey yes). The dedicated `hermesapp` user is gone (only `root`, `ubuntu`). A new forwarding-only account is a possible trial transport but was not requested.

---

## 1. Deployment topology (verified 13:45–14:05 UTC)

| Item | Value |
|---|---|
| Host | `vps-e6603172` / `51.79.161.243`, Ubuntu 24.04, 4 vCPU, 7.7 GiB RAM + 8 GiB swap, data disk `/dev/sdb1` → `/srv/hermes/data` |
| Containers | `hermes` (`hermes:v1`, started `2026-12-18T09:17:35Z`), `hindsight-pg` (pgvector/pgvector:pg16), `searxng` (searxng/searxng) |
| Hermes image | built from `/home/ubuntu/hermes-src` @ `e16f490`; `HERMES_REF` = v1.0.6; `gateway_state.code_sha` `bfc3c81c` |
| Container user | `uid=0(root)` (image default; `Config.User=""`) |
| Mounts | `bind /srv/hermes/data /data rw` (only mount; no docker socket, no host `/proc`, no ssh dirs) |
| Networks | `hermes-net` (172.18.0.2) + default `bridge` (172.17.0.3) |
| Published ports | `127.0.0.1:8642 → 8642` **only** |
| Host listeners | `0.0.0.0:22` sshd, `*:80` + `*:443` caddy, `127.0.0.1:8642` docker-proxy, `172.17.0.1:5432` hindsight-pg, `172.17.0.1:8888` searxng, `127.0.0.1:2019` caddy admin, DNS stubs |
| Container listeners | `0.0.0.0:8642` wrapper, `127.0.0.1:9119` dashboard, `127.0.0.1:9177` hindsight-api |
| Host cron | `* * * * *` auto-pull + deploy; `* * * * *` hindsight watchdog; `*/5` privacy_guard.py; `30 3 * * *` R2 incremental backup |
| Host users | root, ubuntu; no `hermesapp` |
| Files | `/data/.hermes` 0700 root; `/data/.hermes/.env` 0600 root; `config.yaml` 0600 root; `/data/.ssh` 0700, `/data/.aws` 0700 |

**Auto-deploy reality:** a merge to `main` is picked up within a minute, rebuilt and the container recreated (~10 min); `/health` briefly drops. Any change to this repo affects production. Phase A therefore writes only this branch.

## 2. Authentication and route surface

### 2.1 Edge (host 8642, wrapper `/app/server.py` from the repo)
- Public: `/health`, `/setup/login` (GET form / POST creds), `/logout`.
- Gate: `hermes_auth` cookie = `<expires>.<hmac-sha256(expires)>`; HMAC secret is `secrets.token_bytes(32)` **per process start** (all sessions invalid on restart); 7-day max age; cookie path `/`.
- Credentials: `ADMIN_USERNAME` (admin) + `ADMIN_PASSWORD` from `/home/ubuntu/hermes/hermes.env` (docker env). (Values not printed; also present as container env vars.)
- `/setup/api/*` (behind cookie): config GET/PUT, status, logs, gateway start/stop/restart, pairing pending/approve/deny/revoke, OAuth xai/codex, backup jobs/download/restore, config reset, preparation retry, dependencies apply. → management plane.
- WebSocket proxy allow-list: `/api/pty`, `/api/ws`, `/api/events`, `/api/console`, `/api/plugins/*`, `/api/host-terminal`, `/api/audio/*`, `/api/display/ws`, `/api/relay/*`.
- Everything else: reverse-proxied to `http://127.0.0.1:9119` with the wrapper's own dashboard session injected.

### 2.2 Dashboard (container 9119, upstream `hermes_cli/web_routers` = 326 routes)
Largest route families: git 22, dashboard 19, local-models 18, ops 18, messaging 17, profiles 17, cron 16, providers 15, gateway-connections 14, mcp 13, audio 12, tools 12, fs 11, gateway 10, files 9, skills 6, memory 6, env 4, chat 4.
Sensitive examples (all reachable by any authenticated session):
`/api/env` GET/PUT/DELETE, `/api/env/reveal` POST, `/api/config/raw` GET/PUT, `/api/config`, `/api/mcp/servers` (+ `/auth`, `/tools`), `/api/skills` & `/api/skills/content`, `/api/files/*` read/download/upload, `/api/pty` (WS), `/api/console` (WS), `/api/host-terminal` (WS), `/api/git/*` (commit/push/PR), `/api/dashboard/*` plugin install/enable, `/api/profiles/*`, `/api/cron/*`, `/api/oauth/*`, `/api/analytics/config/raw`.
→ **A mobile login that is admitted to this plane obtains shell-level and secret-level capability by design of the current fork.** The mobile-trial control must therefore be a server-side principal policy, not the app's UI.

### 2.3 Mobile app surface (official Hermes Mobile)
- Per upstream docs (fetched 2026-12-18): connects to the **gateway Webapp listener, default port 9120**; recommended remote access = Tailscale Serve (private) or Cloudflare Tunnel; "Direct" expects an `https://` URL with no port; sign-in via Nous Portal OAuth (browser) — basic user/password is "offline/isolated LAN fallback" only.
- This host: webapp disabled → no app listener. Prior working path was the app's **SSH tab** (dedicated forwarding-only SSH user + localhost dashboard), per the removed `hermesapp` setup.
- Connector plugin (disabled) would add push + device tools; its `provides_tools` includes calendar/reminders/health/location/contacts/alarms (device-access permission class).
- Tailscale is not installed on the host (no `tailscale` listener; not checked as a package — treat as "not present in running config").

## 3. Capability matrix (current state, before any mobile trial change)

| Surface | Reachable from | Auth required | Secret/config reach | Command exec | Decision for trial |
|---|---|---|---|---|---|
| `/health` (8642 via Caddy 443) | **public internet** | none | none (status + git_sha) | no | OK to keep; version disclosure only |
| `/setup/login` + `/logout` | public internet | password | no | no | keep, rate-limit/notify on failures (proposed) |
| Wrapper `/setup/api/*` | public internet | cookie | config, env names, backups, gateway, pairing | gateway start/stop | **not for mobile**; admin-only |
| Dashboard API `/api/*` (326 routes) | public internet via wrapper (else container-local) | cookie | `.env`, config, skills, MCP, files | shell: `/api/pty`, `/api/console`, `/api/host-terminal` | **must be denied to the mobile principal** except an allow-list |
| Webapp listener 9120 | — | disabled | — | — | off; enabling is a Gate-2 question |
| Mobile connector plugin API | — | disabled | pairing keys | device tools | off until trial |
| SSH 22 | public internet | password **or** key | ubuntu: host + sudo | host shell | admin only; not the trial route unless a forwarding-only user is recreated |
| Hindsight pg 5432 / SearXNG 8888 | bridge only | pg auth / none | memory db | no | out of mobile path |
| `state.db`, `/data/.hermes` files, `.env` | container root only (agent tools run as root) | — | **yes** | — | the principal OS-boundary problem (Mandatory control A) |

## 4. Data-flow inventory (existing, not mobile-related)

| Destination | Purpose | Mechanism | Notes |
|---|---|---|---|
| `token-plan.maas.qwencloudapi.com` | main/aux/delegation model calls | HTTPS, config `base_url` | every prompt + tool schema leaves here by design |
| 27 MCP servers (23 remote `https://…`, 4 local: mirrornotes npx, semantic-scholar uvx, philosophy node, chroma python) | research/tools | HTTPS/stdio | list in `config.yaml:mcp_servers`; hosts include parallel, githubcopilot, deepwiki, railway, alphai, firecrawl, keenable, getbible, tavily, consensus, scriptura, semantic scholar-and-more, wikipedia/gutenberg/openlibrary (caseyjhand.com), wikidata, vercel |
| Telegram `api.telegram.org` | user channel (long-poll) | outbound HTTPS | only platform enabled |
| `HINDSIGHT_API_URL` (localhost 9177) / Postgres `hindsight-pg` | memory | local | `HINDSIGHT_LLM_API_KEY` to a model vendor |
| Chroma (local `/data/.hermes/vector-store/chroma`) | semantic index | stdio, local | |
| Honcho cloud (hourly mirror cron `:23`; `HONCHO_API_KEY`) | shadow eval — **existing chat-message disclosure path** | HTTPS | brief notes it is not a memory provider; must not be counted as mobile evidence; do not silently disable |
| Cloudflare R2 `hermes` bucket | daily dedupe backup 03:30 UTC | SigV4 HTTPS | **includes `/data/.hermes`?** — verify before trial (backup scope not audited here) |
| GitHub (`GITHUB_TOKEN`, deploy key) | repo fetch/push; auto-pull | HTTPS/ssh | deploy key on host only |
| OVH API (`api.ca.ovhcloud.com`) | read-only API probes | HTTPS | token in `.env` |
| SearXNG (172.17.0.1:8888) | search fallback (not wired) | local | |
| QwenCloud/OpenRouter/DeepSeek/KiloCode/AlphaAI/Firecrawl/Parallel/Tavily/Keenable/Consensus/Grapn/RunPod/Lightning/Vercel | per-key integrations | HTTPS | names only from `.env` (41 keys) |
| Telegram `telegram_dashboard_probe` plugin | dashboard probe → chat_id 9278845400 | outbound | plugin enabled |

**Credential inventory (names only; all 0600 root, same filesystem the agent can read):**
- model: `CUSTOM_PROVIDER_API_KEY`, `CUSTOM_PROVIDER_BASE_URL`, `LLM_MODEL`, `DEEPSEEK_API_KEY`, `OPENROUTER_API_KEY`, `KILOCODE_API_KEY`, `HERMES_CUSTOM_TOKEN_PLAN_…_API_KEY`, `_MODEL_*` (4)
- search/research: `ALPHAI_API_KEY`, `KEENABLE_API_KEY`, `FIRECRAWL_API_KEY`, `MCP_FIRECRAWL_API_KEY`, `PARALLEL_API_KEY`, `MCP_PARALLEL_API_KEY`, `TAVILY_API_KEY`, `CONSENSUS_API_KEY`
- code: `GITHUB_TOKEN`, `MCP_GITHUB_API_KEY`, `VERCEL_TOKEN`
- chat: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USERS`, `TELEGRAM_HOME_CHANNEL`, `GATEWAY_ALLOW_ALL_USERS`
- storage: `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_KEY`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_R2_*` (4)
- memory: `HINDSIGHT_API_KEY`, `HINDSIGHT_API_URL`, `HINDSIGHT_API_DATABASE_URL` (contains a password), `HINDSIGHT_LLM_API_KEY`
- infra: `OVH_API_TOKEN`, `RUNPOD_API_KEY`, `LIGHTNING_API_KEY`, `GRAPHN_API_KEY`
- other files: `/data/.ssh/id_ed25519` (VPS SSH key used by `vssh.sh`), `/data/.aws/credentials` (R2 S3), deploy key on host `/home/ubuntu/.ssh/hermes_deploy`, OAuth token stores under `/data/.hermes/credentials*`.

## 5. Rollback anchor (current known-good state)

- Telegram-only posture: `webapp.enabled=false`; connector plugin disabled; no 9120 listener; no `hermesapp` user; only host port published is `127.0.0.1:8642`.
- Rolling back any trial change = restore those four facts (config toggle, plugin disabled list, port publication, SSH user) and `docker restart`/`start-prod.sh`; Telegram is untouched throughout.
- Container restart cost: `docker restart hermes` ~30–60 s; `start-prod.sh` recreate: waits for idle (cap 600 s), then ~1–2 min; full `deploy.sh` rebuild: ~10 min.

## 6. What was NOT verified here (carry to the plan)

- Whether the official app accepts this host's wrapper URL (sslip.io + cookie login) as **Direct**; no device test was run.
- Whether the app's SSH tab still exists in 1.0.6 as currently shipped; not re-tested after the `hermesapp` deletion.
- Tailscale availability (no binary observed; installation not attempted).
- Content of the R2 backup scope (whether `.env`/credentials are included) — must be checked before the trial; do not assume.
- `HERMES_MOBILE_PUSH_*` absent → push relay unconfigured; connector pairing state unknown (plugin disabled).
- Caddy has no access log persisted (only error-level entries seen); per-request public access visibility is therefore incomplete.

## 7. Evidence commands (re-runnable, read-only)

```
vssh 'docker inspect hermes --format "image={{.Config.Image}} user={{.Config.User}} privileged={{.HostConfig.Privileged}} net={{.HostConfig.NetworkMode}} capadd={{.HostConfig.CapAdd}} capdrop={{.HostConfig.CapDrop}} sec={{.HostConfig.SecurityOpt}} readonly={{.HostConfig.ReadonlyRootfs}}"; docker port hermes; docker inspect hermes --format "{{range .Mounts}}{{println .Type .Source .Destination .RW}}{{end}}"'
vssh 'sudo ss -ltnup; sudo ufw status; sudo cat /etc/caddy/Caddyfile; systemctl is-active caddy'
vssh 'for p in /health /api/health /setup/api/status /api/skills /api/mcp/servers /api/env /api/config/raw /api/sessions; do printf "%s " $p; curl -s -m 6 -o /dev/null -w "%{http_code}\n" "https://51-79-161-243.sslip.io$p"; done'
vssh 'docker exec hermes sh -lc "cat /proc/net/tcp | head -5; stat -c \"%a %U %G %n\" /data/.hermes /data/.hermes/.env /data/.hermes/config.yaml"'
# config (names only, no values): /data/.venvs/code/bin/python + yaml print of webapp/plugins/mcp_servers keys
# repo: server.py (routes, gate), hermes_cli/web_routers/*.py route count (326)
```
