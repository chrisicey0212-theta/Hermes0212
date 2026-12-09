# Multiple Messaging Bots on One Deployment

One profile carries exactly one bot token per platform. The dashboard's Telegram card is **per-profile** — a second bot is a second profile, not a second field on that card. Gateway multiplexing (`gateway.multiplex_profiles`, on by default; an explicit `false` is retired and rewritten to `true`) means a single gateway process serves every profile on the box, so adding a bot adds no process, service, or port.

## Pick the route before touching anything

| Wanted | Route |
|---|---|
| Separate identity, own memory/skills/sessions/allowlist | New profile (built-in) |
| Same agent, second name/allowlist, shared memory and tools | `multi-telegram` or `hermes-multibot` plugin — configured in `config.yaml` + `.env`, not the dashboard Channels card |
| Just parallel conversations, one bot | `/topic` threads — `references/telegram-dm-topics.md` |

When the request is "another bot", surface this choice first: the profile route produces a *different agent*, and users usually assume shared memory.

## Profile route — dashboard steps

1. BotFather `/newbot` → new token. Never reuse a token an existing profile already polls.
2. **Profiles → CREATE** (quick: name, clone-from-default, model) or **BUILD** (`/profiles/new`, full flow: model, MCPs, skills). Clone semantics: config, model, skills, SOUL and curated memory are copied; messaging bot tokens are deliberately left behind (`--clone-channels` opts in). A blank create inherits the current profile's API keys and model, no tokens.
3. **Switch the profile with the sidebar switcher** (hamburger menu on mobile; an amber banner names the managed profile while selected). Config, API keys, Skills, MCP, Models and Chat all follow the switcher.
4. **Channels → <platform> → Configure**: paste the new token, set the allowlist, enable. **Restart gateway** from the same page — credentials go to that profile's `.env`, the enabled flag to its `config.yaml`. The API Keys page can set messaging tokens too; same write target, but Channels is the per-platform form with allowlist and enable toggle.
5. Verify: Channels shows a live connection and a DM to the new bot answers.

## Gateway topology — check the live state, don't assume

- `hermes config get gateway.multiplex_profiles` → `true`: the running gateway serves all profiles; a new profile is picked up automatically.
- `hermes profile list` shows what exists; a directory under `profiles/` is only a profile when it carries identity files (`config.yaml`, `.env`, `SOUL.md`, `profile.yaml`, `auth.json`, `state.db`).
- `hermes -p <name> gateway start` while the host gateway runs **attaches** (prints the host PID and served set) — it does not start a second process.
- The dashboard is machine-level; gateway processes stay per-profile and are managed with `hermes -p <name> gateway …`.

## Pitfalls

- **Writing the token before switching profiles configures `default`.** The Channels form writes to the *selected* profile — check the switcher (amber banner) first.
- **One token, one polling gateway.** Telegram rejects concurrent polling; a duplicate token is parked as `fatal / duplicate_credential` and the channel never shows a connection.
- **A new profile is a new agent.** No shared memory, sessions or skills unless cloned; give it its own SOUL/USER/MEMORY or expect a stranger. Never point two agent processes at one profile home — their memory writes compound.
- **Plugins are identity separation, not isolation.** `multi-telegram` / `hermes-multibot` share the profile's model, memory and tools; separate OS users or containers are the isolation boundary.
- **On mobile the profile switcher hides behind the hamburger** — the desktop sidebar shows it; don't tell a phone user to look for a sidebar.
