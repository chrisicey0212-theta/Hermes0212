# Hosted Deployments (Railway, Docker, Fly, Render)

Answer "which host is this / is it linked?" from inside the running process.
The session shell **is** the container, so env vars and mounts are ground
truth — a local install has none of them. Never infer the host from how the
user phrases the question.

## Railway

Railway injects identity and deploy metadata as env vars. Read them, never
echo secrets:

```bash
env | grep -E '^RAILWAY_' | sed -E 's/(KEY|TOKEN|SECRET)=.*/\1=<set>/'
```

What to look at, and what it proves:

- `RAILWAY_PROJECT_NAME` / `RAILWAY_PROJECT_ID`, `RAILWAY_SERVICE_NAME` /
  `_SERVICE_ID` — which project+service this container belongs to.
- `RAILWAY_ENVIRONMENT_NAME`, `RAILWAY_REPLICA_REGION` — production/staging, region.
- `RAILWAY_PUBLIC_DOMAIN`, `RAILWAY_STATIC_URL` — the URL the user opens.
- `RAILWAY_PRIVATE_DOMAIN` — internal mesh name (`<svc>.railway.internal`,
  resolves to an `fd12:…` IPv6).
- `RAILWAY_VOLUME_NAME`, `RAILWAY_VOLUME_MOUNT_PATH` — where persistent data lives.
- `RAILWAY_GIT_REPO_OWNER` / `_NAME`, `RAILWAY_GIT_BRANCH`, `RAILWAY_GIT_COMMIT_SHA`
  / `_MESSAGE` — the repo+branch+commit that was deployed. This is how you say
  "what code is live" without guessing.
- `RAILWAY_DEPLOYMENT_ID`, `RAILWAY_REPLICA_ID`, `RAILWAY_SNAPSHOT_ID`.

Corroborating tells: PID 1 is `tini`, hostname is a container hash (not the
service domain), `/etc/resolv.conf` carries `search internal railway.internal`.

## Persistent volume — check before promising data survives redeploys

```bash
echo "$HERMES_HOME"; df -h "$RAILWAY_VOLUME_MOUNT_PATH"
```

If `$HERMES_HOME` sits on the volume (commonly `RAILWAY_VOLUME_MOUNT_PATH=/data`
and `HERMES_HOME=/data/.hermes`), config, skills, sessions, `state.db` and
memory persist; otherwise every redeploy resets to the image. Check this first
when a user reports "my settings vanished after a deploy."

## Is the public URL actually serving?

```bash
curl -s -o /dev/null -w '%{http_code} %{redirect_url}\n' https://$RAILWAY_PUBLIC_DOMAIN/
```

`401`/`302` is healthy for a dashboard behind an auth gate. Connection refused
or `404` means the service is not serving — look at deploy logs, not DNS.

## Identity hygiene

Match an instance on **project + service + public domain**. Deployment IDs,
replica IDs and container hostnames change on every restart, so never claim
"same deployment" from an ID quoted in an earlier message.

## Other hosts, quick tells

- **Docker**: `/.dockerenv` exists, PID 1 is `tini`/`dumb-init`.
- **Fly.io**: `FLY_*` env vars, `/etc/fly` / `fly.toml`.
- **Render**: `RENDER_*` env vars (`RENDER_SERVICE_ID`, `RENDER_EXTERNAL_URL`).

## Template deployments

The `hermes-agent-template` deploys from a GitHub repo: Railway redeploys on
push to the tracked branch, and `RAILWAY_GIT_BRANCH`/`_SHA` tell you which
commit is live. Editing a variable in the dashboard triggers a redeploy and a
container restart; the volume is preserved, the container filesystem is not.
Put durable state on the volume only.

## Credentials injected by the template

Verify every injected key before trusting it: a template variable is named by
whatever generated it, so a *model id* can land in an *API key* slot. Cheapest
probe is Hermes itself —

```bash
hermes doctor
hermes chat -q "say ok"   # a forced completion surfaces auth errors verbatim
```

If the provider answers `Authentication Fails, Your api key: ****lash is invalid`,
do two checks before blaming billing or rotation: compare the flagged variable's
**length and tail** against the configured model id, and compare it with the plain
`<PROVIDER>_API_KEY` in `$HERMES_HOME/.env` (the .env value is what the running
agent actually uses). A var like `_MODEL_<PROVIDER>_API_KEY` holding the model
name is a template mis-fill — name it for the user and have them delete it in the
host dashboard, since anything else reading it will 401 the same way.
