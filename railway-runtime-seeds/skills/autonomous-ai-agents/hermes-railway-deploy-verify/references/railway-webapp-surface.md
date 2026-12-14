# Railway serves the Webapp, not the standalone dashboard

**Current state: the Railway browser UI is the standalone `hermes dashboard`. The gateway Webapp was
built, shipped, and rolled back the same day — it fails behind this deployment's authenticating
proxy (see “Status: tried and ROLLED BACK” below). Default `webapp.enabled: false` everywhere.**

Upstream deprecated the dashboard; it renders a banner saying so
(`web/src/components/DashboardDeprecatedBanner.tsx`, present since v1.0.2). Its replacements are the
gateway Webapp (`hermes webapp`) and Hermes Desktop. That makes the switch the destination — but it
is blocked on auth, not on wiring, so do not read this file as an instruction to re-enable it.
Re-enable only after the proxy **presents a credential the gateway's own gate accepts** — the
supported route is the deployment session token in `X-Hermes-Session-Token`, not a cookie bridge
(see “The auth bridge” below).

## It is one server, not two apps

`hermes_cli/web_server_surface.py` defines four surfaces — `serve`, `dashboard`, `gateway`, `webapp` —
selected by `app.state.ui_surface`. Both `dashboard` and `webapp` have `serves_spa=True`; they differ
only in capability flags. `webapp` additionally turns on `host_terminal`, `gateway_ticket`,
`own_origin_cookie_writes`, `web_access`, `browser_files`, `desktop_plugins`, `ui_preferences`,
`gateway_connections`.

`gateway/run_api.py` (~116-131) does the switch when a webapp is configured:

```python
web.app.state.ui_surface = "webapp"
web.app.state.web_dist = webapp.dist        # apps/desktop/dist-webapp
web.app.state.webapp_home = webapp.home
```

`hermes_cli/web_server_dashboard.py` serves whatever `state.web_dist` points at, so the renderer is
swappable — no fork of the serving code is needed.

**Do not build a hybrid** (surface `dashboard` + `web_dist` pointing at the webapp bundle): the UI
loads but its routes 404, because `POLICIES["dashboard"]` gates `host_terminal`, `gateway_ticket`,
`browser_files` and `desktop_plugins` off. Use the real `webapp` surface.

## Config (mounted Hermes home `config.yaml`)

```yaml
webapp:
  enabled: true
  host: 127.0.0.1
  port: 9119            # the published port; upstream default is 9120
  public_url: https://hermes-agent-production-894b1116.up.railway.app
```

`hermes webapp --status` reports whether the gateway is serving it. `hermes gateway migrate
--backends --apply --dry-run` is a read-only report; in a container it refuses to migrate
automatically and prints the manual steps.

## The image must build the bundle

The gateway resolves `webapp_dist_dir(project_root)` → `apps/desktop/dist-webapp`. If it is absent
the webapp refuses to serve: *"NOT_BUILT … Run hermes webapp to build it."* Upstream's image builder
does **not** build it, so the operator builder wires it:

- `template_helpers/build_hermes_image.py` `frontends()` runs
  `node apps/desktop/scripts/build-webapp.mjs` (that script mirrors inputs into a private workspace
  and installs there with `electron: false` and ignore-scripts, so the checkout's native Desktop
  install is never relinked), copies the result to `PAYLOAD/webapp`, and `.build` joins the cleanup
  list.
- `assemble()` passes `frontends={..., "webapp": PAYLOAD / "webapp"}`. The generic assembler already
  supports the key: `scripts/build/agent.py::plant_surfaces` copies it to
  `repo/apps/desktop/dist-webapp`.

Cost: roughly **+55 MB** of image and **+80 s** of build. Requires node >= 26 and pnpm.

## Wrapper

`server.py` is an asyncio reverse proxy in front of `127.0.0.1:9119`, and its auth is **cookie-based**
(`_is_authenticated`, ~line 1720), not HTTP Basic — so the webapp's browser WebSocket handshake
passes. (An earlier revision of this note said Basic auth; that is wrong, and it would have talked a
reviewer out of a working design.)

The `Dashboard` class spawns `hermes dashboard --host 127.0.0.1 --port 9119 --no-open --skip-build`
as a supervised child; `server.py` (~1995) separately spawns `hermes gateway run --replace
--external-supervisor`. With the webapp, **the gateway owns 9119**, so the dashboard child must not
be spawned — otherwise the port is taken, the child respawn-loops, and every proxied page 503s.

Guard **once, at the spawn site**: `webapp_owns_dashboard_port()` checked at the top of
`Dashboard.start()`, not at each call site. It must read the same `webapp` block the gateway reads,
through vendored `hermes_yaml` — `yaml`/PyYAML is **not importable in the runtime env**, and a
`try: import yaml` guard silently returns "not mine", leaving the collision in place.

Rollback is `webapp.enabled: false`: the port returns to the dashboard child and the
deprecated-but-working UI comes back.

## The config must reach an existing volume

The seed copy in `start.sh` fires **only for a fresh home**, so editing the seeded `config.yaml`
alone does nothing on production. The boot path therefore needs an idempotent migration
(`template_helpers/ensure_webapp_config.py`): append the block once, no-op when **any** top-level
`webapp:` key already exists (so an operator's `enabled: false` survives reboots), never rewrite
existing bytes, and let the seed handle the absent-file case. It must stay dependency-free — detect
the key textually rather than parsing YAML.

## Surface notes

`client_direct_voice=False` on the webapp surface: voice rides gateway connections there rather than
a direct client socket.

## Status: tried and ROLLED BACK

**The Webapp shipped (`4fc9c2a02a36`) and was rolled back the same day. The image build, wrapper guard
and config migration all worked as designed — the blocker is authentication, not wiring.**

### Root cause: two independent session gates

The wrapper authenticates the browser with its own `hermes_auth` cookie (`COOKIE_NAME`,
`_is_authenticated` ~1720 — cookie-based, NOT Basic). The gateway's Webapp expects a *different*
cookie family: `hermes_session_at`, `hermes_session_rt`, `hermes_webapp_signin`, and per-gateway
`hermes_session_at_<digest-of-gateway-home>` (`hermes_cli/dashboard_auth/cookies.py`), path-scoped via
`prefix_from_request`.

Behind the proxy the browser only signs in at the wrapper edge, so it never holds the gateway cookie:

1. `apps/desktop/src/lib/browser-transport.ts:663 ticketedWebsocketUrl` mints a one-use ticket via
   **`/api/webapp/socket-ticket?socket=<name>`** before dialling `/api/ws`.
2. That returns 401 `{"error":"unauthenticated","reason":"no_cookie"}`.
3. No ticket → WS fails → *"Hermes couldn't start — Could not connect to Hermes gateway (WebSocket
   error before open)"*.

The dashboard never hits this because the wrapper shares `HERMES_DASHBOARD_SESSION_TOKEN` with it.
`POLICIES["webapp"]` sets `withhold_session_token` / `own_origin_cookie_writes` — it assumes the
browser talks to the gateway **directly**, not through an authenticating proxy.

### The auth bridge: present the deployment token, do not bridge cookies

**Read the gate before designing a bridge.** The gateway already accepts a non-cookie credential:
`hermes_cli/dashboard_auth/middleware.py` consults `_session_token_header_session(request)` when
**no** session cookie is present (the no-cookie branch, just before it emits `no_cookie`). That helper
reads **`X-Hermes-Session-Token`** and verifies it with the registered `session-token` provider, gated
by `webapp_sign_in.access_token_works_alone()`, which returns true for `_is_deployment_token(token)` —
the deployment session token the provider read at startup. The same predicate backs a socket's
`?token=`, so the WebSocket leg is covered too. A verified header session returns before the Webapp
sign-in-binding check, so the browser's missing `hermes_webapp_signin` never matters.

So the bridge is two edits, not a cookie translation layer:

1. **Give the gateway the token.** `server.py` already generates it (`_DASHBOARD_SESSION_TOKEN =
   secrets.token_urlsafe(32)`) and passes it in `build_dashboard_env()` — but the gateway child is
   spawned with `build_hermes_env()`, which does **not** carry it. Until the gateway env includes
   `HERMES_DASHBOARD_SESSION_TOKEN=<the same value>`, its session-token provider has nothing to
   match and the header path can never succeed.
2. **Inject it on the proxy leg.** Add `X-Hermes-Session-Token` to every proxied HTTP request and to
the WebSocket upgrade — header on `websockets.connect` (mind the installed version's
`additional_headers` vs `extra_headers`), or `?token=` on the upgrade URL, which the gate explicitly
supports. One mechanism, chosen once, documented in a comment.

Keep both inert when `webapp_owns_dashboard_port()` is false: the dashboard path is the rollback and
must stay byte-identical in behaviour. Never log the token value.

Two traps when an agent proposes this bridge from outside the repo:

- **Verify the suggested edit against the wrapper before applying it.** A proposal to “spawn the
gateway instead of the dashboard” is wrong here — `server.py` already runs `hermes gateway run
--replace --external-supervisor`, so that edit starts a second gateway.
- **The per-gateway cookie suffix is a red herring.** `gateway_cookie_name(bare, gateway)` returns
  `hermes_session_at_<gateway>` on the Webapp and the bare name elsewhere, so a proxied bare cookie is
  not read — but chasing that leads to a cookie-merge layer that still cannot satisfy
  `hermes_webapp_signin`. The header path sidesteps the whole family.

### Verify before re-enabling

The honest gate is a **`ws_ticket_minted` event plus a real `/api/ws` upgrade** — not the SPA loading,
and not a 401 on the ticket endpoint (that 401 is what the broken state also returns). Deploy-log
filters can also come back empty over the window you care about; the gating predicate in code is
cheaper and decisive, so read the `reason` value's source rather than hunting logs.

### Diagnostics that cost time

- `/api/ws` IS already in the fail-closed `PROXIED_WS_PATHS` allowlist. The path was never the
  problem; check the ticket mint before blaming the WS list.
- `pgrep -af "hermes dashboard"` MISSES the child — it runs as `python -I -c <huge inline script> ...
  dashboard --host ...`. Use `ps -eo pid,args` and match the trailing argv, or probe the port.
- Bundle discriminator: the dashboard ships `/favicon.ico`, the Webapp bundle does not (it has
  `ds-assets`, `apple-touch-icon.png`, `hermes.png`). 200 on `/favicon.ico` ⇒ dashboard.
- `hermes gateway restart` is BLOCKED inside the gateway process. Use a Railway service restart or an
  outside shell; `start.sh` then re-reads config.
- Config edits must use `hermes config set webapp.enabled false`; file tools refuse to write
  `/data/.hermes/config.yaml`.

### Rolling a config flag back: every write path, not just live

A rollback is not done when the live home reads `false`. **Three separate paths can write
`webapp.enabled`, and the flag must be flipped in all of them**:

1. `/data/.hermes/config.yaml` via `hermes config set webapp.enabled false` — the live home.
2. `railway-runtime-seeds/config.yaml` — a **fresh** home seeds the Webapp on and reproduces the
   broken UI. An existing home is safe because the migration no-ops once a `webapp:` key exists.
3. `template_helpers/ensure_webapp_config.py` `BLOCK` — a hardcoded copy of the block that is
   appended to any home **without** a `webapp:` key, with `enabled: true`. The seed fix alone leaves
   this path re-enabling it.

**Grep the literal flag value (`grep -rn "enabled: true"`), not the key name**, across both
`railway-runtime-seeds/` and `template_helpers/` — the helper's copy is not next to the seed, so a
key-name search finds the migration function and misses the payload it writes. Keep the image build
and the `Dashboard.start()` guard in place: they make the eventual re-enable a one-line flip, and
they are inert while the flag is off.
