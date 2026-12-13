# Bridging the wrapper's login into a gateway-served Webapp

Why the Webapp dies behind `server.py`, and the supported seam that fixes it without touching the browser.

## The two gates

`server.py` authenticates the browser with its own `hermes_auth` cookie. The gateway-served Webapp
reads a *different* family — `hermes_session_at[_<gateway-digest>]` — so every gated endpoint answers
`401 {"reason":"no_cookie"}`. The first casualty is `POST /api/webapp/socket-ticket`: no one-use
ticket is minted, and the UI dies with "WebSocket error before open" even though the page loads.

Do not try to copy session cookies across. Names are per-gateway, and `webapp_sign_in` binds a
browser login to the credential it was made with.

## The supported seam: the deployment session token

`hermes_cli/dashboard_auth/middleware.py` falls back, **only when no session cookie is present**, to
`_session_token_header_session()` reading **`X-Hermes-Session-Token`**, verified by the registered
`session-token` provider. `webapp_sign_in.access_token_works_alone()` admits it via
`_is_deployment_token()` — the token that provider read at startup from `HERMES_DASHBOARD_SESSION_TOKEN`.

The wrapper already generates that token (`_DASHBOARD_SESSION_TOKEN`) but historically passed it only
to the dashboard child. It reaches the Webapp gate only after both halves are done:

1. Put `HERMES_DASHBOARD_SESSION_TOKEN` in the **gateway** child env — without it the provider never
   registers and the header verifies nothing.
2. Inject the token on proxied traffic.

## Sockets are a different gate — use `?token=`, not the header

The `X-Hermes-Session-Token` seam lives in an `@app.middleware("http")`. Starlette never runs HTTP
middleware for a WebSocket scope, so a header on the socket leg is inert. The upgrade gate is
`_ws_auth_reason` (`hermes_cli/web_server_chat.py`), which reads `?ticket=` then `?token=` and only the
`X-Hermes-Gateway-Ticket` header. Append `?token=<deployment token>` to the upstream URL; that path
runs `verify_bearer → access_token_works_alone → _is_deployment_token`. Appending it last keeps a
client-supplied credential first, and `?ticket=` still wins on ticket dials.

## Details that bite

- **`webapp_owns_dashboard_port()` costs ~7 ms** on a real `config.yaml`. Never call it per request;
  latch the decision where the env is built, and reset the latch on the else-branch — otherwise a
  standalone dashboard child that never registered the token still receives it.
- **Read config with `hermes_yaml`**, not `yaml` — PyYAML is not in the runtime env and a bare
  `import yaml` guard fails silently into "not mine".
- **Cookie injection can bypass the header.** The header is consulted only when no session cookie
  arrived, so a successful `_merge_session_cookie` hides the bridge. Skip cookie injection while the
  bridge is active.
- **Route coverage is partial.** The wrapper's `WebSocketRoute` list is not the Webapp's socket list —
  `/api/host-terminal`, `/api/audio/speak`, `/api/audio/transcribe` and `/api/relay/<id>` are dialled
  too (`hermes_cli/web_session_sockets.py`). Host terminal and voice stay broken without routes.
- **Never log the token**, and keep it out of any browser-visible response or error page.

## Verifying the fix

The decisive probe is the endpoint that failed, not the page load: with the header set,
`POST /api/webapp/socket-ticket?socket=gateway` must return 200 **and a minted ticket**; without it,
401 `no_cookie`. Then `/api/ws?token=<deployment token>` must be accepted by the upgrade gate and a
bogus token rejected.
