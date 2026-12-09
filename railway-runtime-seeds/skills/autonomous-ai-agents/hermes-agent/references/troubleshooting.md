# Troubleshooting

### Voice not working
1. Check `stt.enabled: true` in config.yaml
2. Verify provider: `python -c "import pm; pm.sync_venv(['stt-whisper'], explicit=True)"` or set API key
3. In gateway: `/restart`. In CLI: exit and relaunch.

### Tool not available
1. `hermes tools` — check if toolset is enabled for your platform
2. Some tools need env vars (check `.env`)
3. `/reset` after enabling tools

### Model/provider issues
1. `hermes doctor` — check config and dependencies
2. `hermes auth` — re-authenticate OAuth providers (or `hermes auth add <provider>`)
3. Check `.env` has the right API key
4. **GitHub Copilot** (`copilot` / `copilot-acp`) lives in the `github-copilot` labs plugin (`hermes plugins install github-copilot`); sign in with `hermes auth add copilot` — `gh` CLI logins are not read.
5. **A key that 401s:** identify which variable Hermes actually resolves (env → `$HERMES_HOME/.env` → `auth.json`) before touching config, and validate it against the provider's `/models` endpoint — see `references/providers-and-models.md` → "Diagnosing a 401". The error body echoes a masked fragment of the offending key plus its length, so compare fragment and length against each candidate variable: one holding a model name or other non-key — common when a deploy template maps `model` into `_MODEL_<PROVIDER>_API_KEY` — is identifiable in a single request, and the working key may have been sitting in `.env` the whole time.

### "Which deployment / model am I actually talking to?"

Hosted deployments answer this from inside the container — never from memory or the session header alone. Inspect the platform-injected identity variables in the environment (Railway prefixes them `RAILWAY_`: `_PROJECT_NAME`, `_SERVICE_NAME`, `_ENVIRONMENT_NAME`, `_PUBLIC_DOMAIN`, `_VOLUME_MOUNT_PATH`, `_GIT_COMMIT_SHA`, `_REPLICA_ID`, `_DEPLOYMENT_ID`; Fly uses `FLY_APP_NAME`/`FLY_REGION`; Cloud Run uses `K_SERVICE`). Then read the live model settings out of `$HERMES_HOME/config.yaml` (`model.default`, `model.provider`, `model.base_url`).

Match a deployment on **project + service + public domain**. Deployment and replica IDs, and the container hostname, change on every redeploy, so quoting them back as stable identifiers is wrong.

Ground every model claim against the provider's `/models` endpoint using the key Hermes actually resolves — the response carries the canonical model name, context window, and modalities for the configured id, none of which the session header shows.

Also confirm `$HERMES_HOME` sits on the mounted volume (e.g. `/data/.hermes` with the volume at `/data`). If it does not, memory, sessions, skills, and `gh` credentials silently reset on the next deploy.

### Changes not taking effect
- **Tools/skills:** `/reset` starts a new session with updated toolset
- **Config changes:** In gateway: `/restart`. In CLI: exit and relaunch.
- **Code changes:** Restart the CLI or gateway process

### web_extract shows a stale page (result caching)
`web_search`/`web_extract` cache results for 20 minutes (PR #94618) — a
repeat fetch of the same URL within the TTL is served from cache, which
can look like "my website changes aren't showing up."

Automatic carveouts (always fetched live, never cached):
- localhost / 127.0.0.1 / `*.local` / `*.localhost` / single-label LAN
  hostnames / private + link-local IP ranges (dev servers, hot-reload
  builds, chat-GUI artifact previews)
- URLs matched by `security.website_blocklist`
- failed responses and keyless-rescue-served responses

Developing a site tested over the PUBLIC internet (Vercel/Netlify
preview, ngrok/cloudflared tunnel, staging domain)? Public DNS isn't
auto-carved-out — list the host in config.yaml:

```yaml
web:
  cache_exempt_hosts:      # always fetched live; effective immediately
    - mysite.vercel.app
    - "*.ngrok-free.app"
    - mysite.dev           # suffix match: also covers preview.mysite.dev
```

Blunt instruments: `web.cache_ttl_minutes: 1` (min) or
`web.cache_enabled: false` disables both caches entirely.

### Skills not showing
1. `hermes skills list` — verify installed
2. `hermes skills config` — check platform enablement
3. Load explicitly: `hermes -s name` (or the skill's own `/<name>` slash command)

### Gateway issues
Check logs first: `read_file` the last page of `~/.hermes/logs/gateway.log` (offset from `total_lines`), or `search_files` it for `[Ff]ailed to send|[Ee]rror` (matches come back oldest first, 50 at a time: for the newest, repeat with `offset` 50, 100, … until a call returns fewer than 50).

Common gateway problems:
- **Gateway dies on SSH logout**: Enable linger: `sudo loginctl enable-linger $USER`
- **Gateway dies on WSL2 close**: WSL2 requires `systemd=true` in `/etc/wsl.conf` for systemd services to work. Without it, gateway falls back to `nohup` (dies when session closes).
- **Gateway crash loop**: Reset the failed state: `systemctl --user reset-failed hermes-gateway`

### Platform-specific issues
- **Discord bot silent**: Must enable **Message Content Intent** in Bot → Privileged Gateway Intents.
- **Slack bot only works in DMs**: Must subscribe to `message.channels` event. Without it, the bot ignores public channels.
- **Windows-specific issues** (`Alt+Enter` newline, WinError 10106, UTF-8 BOM config, line endings): see `references/windows-quirks.md`.

### Auxiliary models not working
If `auxiliary` tasks (vision, compression, session_search) fail silently, the `auto` provider can't find a backend. Either set `OPENROUTER_API_KEY` or `GOOGLE_API_KEY`, or explicitly configure each auxiliary task's provider:
```bash
hermes config set auxiliary.vision.provider <your_provider>
hermes config set auxiliary.vision.model <model_name>
```

### "Reset permissions" / auto-approving everything
See `references/security-privacy.md` — wipe the "Always allow" stores, don't touch yolo mode.

