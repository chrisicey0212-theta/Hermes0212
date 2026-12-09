# Get Credentials

Firecrawl users can get an API key in four ways:

- **Dashboard or CLI (default)** — browser sign-in, CLI `--browser` auth, install skills/MCP, or create an API key in the dashboard. Continue with Path D below, or run the install steps first.
- **AgentID** (agents with an AgentMail identity): if your AgentMail org is verified and you can drive a browser, open `https://www.firecrawl.dev/signin/agentid/start?redirect=/app/api-keys` and sign in as yourself: authorize the waiting sign-in from your inbox. A new account accepts the terms first, then lands on the API keys page, where you copy the key. AgentID is a browser OAuth sign-in, separate from WorkOS ID-JAG below.
- **WorkOS ID-JAG** (supported agent platforms only) — if your platform can mint a WorkOS ID-JAG identity assertion, fetch `https://www.firecrawl.dev/auth.md` and follow it end-to-end. Do not run the browser or CLI auth flow in Path D.
- **Stripe Projects** (projects already on the Stripe CLI) — if the repo has a `.projects/` directory or `stripe projects status` succeeds, run `stripe projects add firecrawl/api --name firecrawl` and then `stripe projects env --pull`. The key lands in `FIRECRAWL_API_KEY` and no browser step is needed. Guide: https://docs.firecrawl.dev/integrations/stripe-projects

Which should I use? Stay on this page unless you know your platform supports WorkOS ID-JAG. A connector, plugin, or MCP OAuth connection needs no API key.

How you might arrive:

- Docs or website sent you here — start with Install in SKILL.md for connector, MCP, and CLI onboarding.
- **API 401:** Path D is the default. Use the WorkOS ID-JAG option above only if ID-JAG applies.
- Keyless call refused (a 403 or 429 with a signup_url, a `firecrawl.dev/k/...` link, or an MCP `KEYLESS_*` error): authenticate the surface that was refused, then retry: for the API or an SDK, do Path D (your human approves once in the browser and the key comes back to you) and send `Authorization: Bearer <key>`; for MCP, reconnect through OAuth at `https://mcp.firecrawl.dev/v2/mcp-oauth`; for the CLI, run `firecrawl login --browser`.
- Direct URL — you are reading the right doc for browser/CLI onboarding.
- **Already have FIRECRAWL_API_KEY** — skip credential setup; pick a path from Choose Your Path. (The Hermes Railway host already has it in `/data/.hermes/.env`.)

Human-readable overview: https://docs.firecrawl.dev/ai-onboarding#get-credentials

---

# Path D: Account Authorization Or API Key

Use this when the human still needs to sign up, sign in, authorize access, or obtain an API key. This is the default credential path for coding agents and human-in-the-loop auth.

If you ran the install command with `--browser`, the human was already prompted to sign in. Check if the key is available before running this flow. If you already have a valid `FIRECRAWL_API_KEY`, skip this path.

If the project uses Stripe Projects (a `.projects/` directory exists or `stripe projects status` succeeds), skip the browser flow too: run `stripe projects add firecrawl/api --name firecrawl` and `stripe projects env --pull`, then continue with `FIRECRAWL_API_KEY`.

If you're the human reading this in the browser, create an account or sign in at: https://www.firecrawl.dev/signin?view=signup&source=agent-suggested

If you're an agent and need the human to authorize an API key, use this flow:

Step 1 — Generate auth parameters:

```bash
SESSION_ID=$(openssl rand -hex 32)
CODE_VERIFIER=$(openssl rand -base64 32 | tr '+/' '-_' | tr -d '=\n' | head -c 43)
CODE_CHALLENGE=$(printf '%s' "$CODE_VERIFIER" | openssl dgst -sha256 -binary | openssl base64 -A | tr '+/' '-_' | tr -d '=')
```

Step 2 — Ask the human to open this URL:

```
https://www.firecrawl.dev/cli-auth?code_challenge=$CODE_CHALLENGE&source=coding-agent#session_id=$SESSION_ID
```

If they already have a Firecrawl account, they'll sign in and authorize. If not, they'll create one first and then authorize. The API key comes back to you automatically after they click "Authorize."

Step 3 — Poll for the API key:

```
POST https://www.firecrawl.dev/api/auth/cli/status
Content-Type: application/json

{"session_id": "$SESSION_ID", "code_verifier": "$CODE_VERIFIER"}
```

Poll every 3 seconds. Responses:

- `{"status": "pending"}` — keep polling
- `{"status": "complete", "apiKey": "fc-...", "teamName": "..."}` — done

Step 4 — Save the key to the environment file (never into a skill file or chat) and continue:

```bash
echo "FIRECRAWL_API_KEY=fc-..." >> .env
```

On the Hermes host, keys belong in `/data/.hermes/.env`; the MCP server reads `MCP_FIRECRAWL_API_KEY` (seed it with the same value).

---

# Session-specific auth

No keys are stored in this skill. Read `FIRECRAWL_API_KEY` from the environment/.env at runtime; never paste it into skill files, chat, or logs.
