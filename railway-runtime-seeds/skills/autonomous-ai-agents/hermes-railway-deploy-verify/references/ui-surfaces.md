# Hermes web UI surfaces: dashboard vs webapp

One FastAPI server, four selectable **surfaces**. ``webapp`` is not a separate app to merge into the
dashboard — it is the same server serving a different renderer with a wider capability policy. Answer
"can we absorb the webapp into the dashboard" with this map, not with a merge plan.

## The four surfaces

``POLICIES`` in ``hermes_cli/web_server_surface.py`` is the whole story. Each surface is a
``SurfacePolicy`` of capability flags that gate routes to 404:

| flag | serve | dashboard | gateway | webapp |
|---|---|---|---|---|
| serves_spa | – | ✓ | ✓ | ✓ |
| host_terminal | ✓ | – | ✓ | ✓ |
| launch_link | – | ✓ | – | ✓ |
| gateway_ticket | – | – | – | ✓ |
| web_access | – | – | ✓ | ✓ |
| browser_files | – | – | – | ✓ |
| desktop_plugins | – | – | – | ✓ |
| ui_preferences | – | – | – | ✓ |
| own_origin_cookie_writes | – | – | – | ✓ |
| gateway_connections | – | – | – | ✓ |
| client_direct_voice | ✓ | ✓ | ✓ | – |

``surface(state)`` returns ``state.ui_surface`` when set, else ``gateway`` if ``state.gateway_runner``
exists, else ``dashboard``.

## How the switch actually happens

``gateway/run_api.py`` — when a ``webapp`` is configured on the listener state, the gateway sets, in one
block:

- ``state.ui_surface = "webapp"``
- ``state.web_dist = webapp.dist`` — the renderer directory
- ``state.webapp_home``
- rotates ``web._SESSION_TOKEN``, keeps the browser credential in the home so tabs survive a restart,
  and preserves an explicitly provisioned ``HERMES_DASHBOARD_SESSION_TOKEN``; the page never carries
  the credential.

The serving code is renderer-agnostic: ``hermes_cli/web_server_dashboard.py`` serves
``getattr(application.state, "web_dist", None) or WEB_DIST``, and its own comment names the Webapp's
`dist-webapp` as the alternate renderer. So swapping the UI is a pointer change plus a policy change,
never a second server.

## Build target

- ``apps/desktop`` is an Electron app, but its renderer is plain Vite/React and builds for the browser:
  ``pnpm build:webapp`` (``apps/desktop/scripts/build-webapp.mjs``) → ``apps/desktop/dist-webapp``.
- Requires node ≥ 26 (asserted in ``apps/desktop/package.json`` engines) and pnpm from repo root.
  Our image's ``/opt/hermes/tools/pnpm-12.15.0-linux-x64`` plus node v26 satisfies it.

## The hybrid shortcut is a trap

Keeping ``surface=dashboard`` while pointing ``web_dist`` at ``dist-webapp`` loads the UI but its
routes 404: dashboard leaves ``host_terminal``, ``gateway_ticket``, ``browser_files``,
``desktop_plugins`` and ``ui_preferences`` off, and those gates are ``route_on(field)`` dependencies
that raise 404 for every caller. Do not ship a widened ``POLICIES["dashboard"]`` to fake a hybrid —
that is an unsupported combination to own forever. Switch the surface.

## Migration checklist (public Railway bind)

1. Build ``dist-webapp``; confirm the directory exists and is untracked/gitignored before committing.
2. Configure the webapp listener (``webapp.enabled/host/port/public_url``) — port 9119, the gateway's
   listener, replacing the separate dashboard process; drop ``HERMES_DASHBOARD=1``.
3. Keep the dashboard launch as a **one-line rollback** in the protected wrapper. The switch changes
   the only UI the operator has; the revert must not require a code edit under time pressure.
4. Re-check the auth gate: ``private_launch(state)`` is ``launch_link and not auth_required`` — on an
   unauthenticated bind the launch link is the only way in, and the webapp enables ``host_terminal``.
   Never expose host terminal on a bind with no auth provider.
5. Verify with an authenticated load. A bare ``curl`` to the SPA proves nothing (see the SKILL.md
   pitfall on 401s); the honest statement is "tests green + deployed sha", with the live UI load left
   to the owner.

## Provenance of a UI banner or notice

Before attributing live UI text to a recent absorb, check whether the file exists in the previous
release ref (``git show <prev-ref>:web/src/...``). A deprecation banner can predate the merge, and
narrating it as "new from the absorb" is a wrong correction that then needs a second one. Grep the
current tree for the component name and confirm its history across both refs first.
