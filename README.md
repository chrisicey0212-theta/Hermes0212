# LLM Agent

A runnable Python research agent and a portable skill for general knowledge research. The Python CLI uses the Parallel REST API for web evidence and an OpenAI-compatible model for planning, source assessment, and synthesis.

The repository is designed for agents that need stronger web search, source evaluation, citation discipline, and bilingual English/Traditional Chinese research behavior.

## Contents

- [`.agents/skills/parallel-general-research/SKILL.md`](.agents/skills/parallel-general-research/SKILL.md) — the main reusable skill.
- [`.agents/skills/parallel-general-research/references/spx-two-method-cross-check.md`](.agents/skills/parallel-general-research/references/spx-two-method-cross-check.md) — SPX ultra-short-horizon two-method workflow: `download ai analysis pack` for pack-forward analysis, and `llm ultra short spx analysis` / `second reverse way analysis` / `reverse way analysis` for the reverse web-first method cross-checked directly against board endpoints.
- [`AGENTS.md`](AGENTS.md) — repo-level operating instructions for agents using this repository.

## What the agent does

1. Understands the user's purpose before searching.
2. Decomposes broad questions into answerable subquestions.
3. Selects the appropriate Parallel tool or API endpoint.
4. Searches English and Chinese sources when relevant, including Traditional and Simplified Chinese query variants.
5. Prioritizes primary, academic, official, and high-quality sources.
6. Cross-checks contested claims and represents competing interpretations fairly.
7. Writes the final report in the user's selected language with adjacent citations.
8. Tracks cost and latency by choosing the cheapest suitable research path.

## Run the agent

Requires Python 3.10+. Install from this repository and set `LLM_API_KEY` and
`PARALLEL_API_KEY` through your shell or secret manager:

```sh
python -m pip install .
export LLM_MODEL=gpt-4.1-mini
gksa "請整理但以理書成書年代的主要爭議" --lang zh-Hant --depth report -o report.md
```

If upgrading an installation created before the repository/package rename, first run
`python -m pip uninstall -y general-knowledge-search-agent`; otherwise both distributions can
own the same `gksa` package and uninstalling either one can break the command.

`LLM_BASE_URL` defaults to `https://api.openai.com/v1`. For Gemini's OpenAI-compatible
endpoint, use `https://generativelanguage.googleapis.com/v1beta/openai/`; for
OpenRouter, use `https://openrouter.ai/api/v1`; for DeepSeek, use
`https://api.deepseek.com`. Set `LLM_MODEL` to the provider's tool-capable model ID.
`--llm-base-url` and `--llm-model` override the corresponding environment variables.
Use only providers you trust with your question and the selected web evidence.

The CLI writes Markdown to stdout unless `-o` is supplied, and reports Parallel costs
on stderr (not LLM provider costs). If it needs a clarification, it prints one
question without researching or creating an output file. Rerun with the original
question and `--clarification "your answer"`. Language and depth are inferred
unless specified; use `--depth quick|overview|report|dossier` to override depth.
Task API deep research is opt-in via `--allow-async`; it can take minutes and adds
cost. This standalone CLI does not connect to MCP or a native search engine and
requires `PARALLEL_API_KEY`. If an endpoint fails during research, it can try another
Parallel endpoint or source and report what it was unable to verify.

### How the Python runtime works

1. It loads the canonical skill as its system prompt and asks the model for a research contract, subquestions, and a language-specific query plan.
2. A bounded Chat Completions tool loop calls Parallel Search, Extract, and Responses, with the optional asynchronous Task tool. Search and synthesized research are leads, not sources the model may cite directly.
3. Extract gives successfully read pages stable source IDs; the runtime checks final citation IDs and replaces them with actual fetched URLs. The model still judges whether those sources support the surrounding claims.
4. Exact USD usage metadata takes precedence; otherwise the client estimates charges from REST usage counts and Parallel list prices.

For Bible studies, the agent automatically chooses a [book, passage, or scholarly-controversy template](.agents/skills/parallel-general-research/references/bible-study-patterns.md)
and adds a series-finale guide when the request calls for a retrospective or a closing session. It keeps the requested passage central, uses English and Chinese sources when requested, and distinguishes textual observations, scholarly interpretations, and application.

Run mocked tests without API keys: `python -m unittest discover -s tests -v`.

### Processing large Parallel responses

Responses API envelopes are large JSON files whose `output` array mixes the search trail with the final answer; reading them raw into a model's context wastes tokens and time. The repo's standard processing tool is [`gksa/envelope.py`](gksa/envelope.py), a schema-aware extractor (the Python runtime applies it automatically before responses reach the model). For MCP hosts or manual analysis, save the raw response and run:

```bash
python -m gksa.envelope response.json   # writes response.compact.json
```

The compact file carries the answer text, citations with their positions in the answer, and a compact search trail (queries run, pages opened) — everything an agent needs, typically 3–5x smaller than the envelope. Generic JSON tools (jq, gron, jmespath) can slice these files but do not know the schema.

## Parallel setup

### MCP

Parallel hosts one MCP server that any client supporting remote servers over
Streamable HTTP can use. It is the preferred integration for this skill because it
preserves the MCP workflow and returns per-call usage metadata.

| Endpoint and auth | Tools |
|---|---|
| `https://mcp.parallel.ai/mcp`, no credentials | Free but rate-limited `web_search`, `web_fetch`, `web_decisions`, `image_search` (`fast` mode only), `find_verticals`, `search_vertical` |
| `https://mcp.parallel.ai/mcp` with `Authorization: Bearer $PARALLEL_API_KEY` (or an `x-api-key` header) | Everything above plus `web_research` and higher rate limits |
| `https://mcp.parallel.ai/mcp?login` with OAuth browser sign-in | Everything above plus `web_research` and higher rate limits, attributed to your Parallel account |

Do not send both an OAuth token and an API key. Quote the URL in shell commands
because `?` is a shell metacharacter.

#### Kilo and OpenCode

Kilo and OpenCode share the `mcp.servers` format. Put the server in **user-global**
config — `$XDG_CONFIG_HOME/kilo/kilo.json` for Kilo (normally
`~/.config/kilo/kilo.json`), `~/.config/opencode/opencode.json` for OpenCode — not in
a project file:

```json
{
  "mcp": {
    "servers": {
      "parallel": {
        "type": "remote",
        "url": "https://mcp.parallel.ai/mcp",
        "oauth": false,
        "headers": { "Authorization": "Bearer {env:PARALLEL_API_KEY}" }
      }
    }
  }
}
```

Set `PARALLEL_API_KEY` in the environment or secret store used to launch Kilo. Kilo
resolves `{env:PARALLEL_API_KEY}` when it connects, so the key never appears in the
file. Project config is untrusted: a header containing `{env:...}` or `{file:...}`
makes Kilo drop the entire server entry before substitution, so a checked-in key
header never takes effect. This repository therefore keeps `parallel` only in trusted
user-global config; the project config carries only instructions and skills.

Without a key, omit `oauth` and `headers` and keep the headerless
`https://mcp.parallel.ai/mcp` URL for the free, rate-limited tools. For OAuth, omit
`oauth` and `headers` and use `https://mcp.parallel.ai/mcp?login`, then run `/mcps`
in Kilo and sign in.

#### Claude Code

Register the server once, with the header that provides the key:

```sh
claude mcp add --transport http parallel https://mcp.parallel.ai/mcp \
  --header 'Authorization: Bearer ${PARALLEL_API_KEY}'
```

If `parallel` is already registered, remove it before re-adding, because a second
`add` with the same name does not replace the first:

```sh
claude mcp remove parallel
```

Run `/mcp` inside Claude Code to confirm the connection. For OAuth, register
`https://mcp.parallel.ai/mcp?login` instead and follow the browser prompt.

#### Codex CLI

```sh
codex mcp add parallel --url https://mcp.parallel.ai/mcp \
  --bearer-token-env-var PARALLEL_API_KEY
```

This writes a `[mcp_servers.parallel]` entry to `~/.codex/config.toml`. Restart Codex
after adding it.

#### Cursor

Add to `~/.cursor/mcp.json`, or `.cursor/mcp.json` for one project:

```json
{
  "mcpServers": {
    "Parallel": {
      "url": "https://mcp.parallel.ai/mcp",
      "headers": { "Authorization": "Bearer ${env:PARALLEL_API_KEY}" }
    }
  }
}
```

#### VS Code

Run **MCP: Add Server** from the Command Palette, choose **HTTP**, and enter
`https://mcp.parallel.ai/mcp`. To configure it by hand, add to `~/.copilot/mcp-config.json`
or a workspace `.mcp.json`:

```json
{
  "mcpServers": {
    "Parallel": {
      "type": "http",
      "url": "https://mcp.parallel.ai/mcp",
      "tools": ["*"]
    }
  }
}
```

#### Gemini CLI

Add to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "Parallel": { "httpUrl": "https://mcp.parallel.ai/mcp" }
  }
}
```

#### Windsurf

In Cascade's MCP menu, open the MCP config file and add:

```json
{
  "mcpServers": {
    "Parallel": { "serverUrl": "https://mcp.parallel.ai/mcp" }
  }
}
```

#### Zed

Zed uses a top-level `context_servers` object in `settings.json`. It does not expand
environment variables, so keep that file private if you paste a key:

```json
{
  "context_servers": {
    "Parallel": {
      "url": "https://mcp.parallel.ai/mcp",
      "headers": { "Authorization": "Bearer YOUR-PARALLEL-API-KEY" }
    }
  }
}
```

#### Other clients

The field that carries the URL differs by client. Use the official installation page
for exact snippets, and always request Streamable HTTP rather than SSE:

| Client | Config file | URL field |
|---|---|---|
| Claude Desktop | Settings, Developer, Edit Config | `command: npx -y mcp-remote <url>` |
| Cline | MCP Servers, Configure | `type: streamableHttp`, `url` |
| Roo Code | `.roo/mcp.json` | `type: streamable-http`, `url` |
| Continue.dev | `.continue/mcpServers/parallel.yaml` | `type: streamable-http`, `url` |
| Kiro | `.kiro/settings/mcp.json` | `url` |
| Google Antigravity | MCP Servers, View raw config | `serverUrl`, plus `headers` for a key |
| OpenClaw | `~/.openclaw/openclaw.json` | `url`, `transport: streamable-http` |
| Amp | terminal | `amp mcp add parallel <url>` |
| OpenHands | `~/.openhands/mcp.json` | `transport: http`, `url` |
| Factory CLI (droid) | terminal | `droid mcp add parallel <url> --type http` |
| fx (Vercel) | terminal | `/mcp add parallel <url>` |

#### Verify and troubleshoot

Probe the server before blaming the client. This passes the key on stdin instead of
the process arguments, where another local user could read it:

```sh
printf 'header = "Authorization: Bearer %s"\n' "$PARALLEL_API_KEY" |
  curl -sS -K - https://mcp.parallel.ai/mcp \
    -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1.0"}}}'
```

- A `serverInfo` result proves only that the endpoint is reachable. An anonymous
  connection returns the same payload, so it does not confirm the key.
- On the unfiltered endpoint used above, authentication is active when a following
  `tools/list` request includes `web_research`; anonymous connections list the free
  tools without it. If the URL or client filters the catalog with `?tools=`, absence
  of `web_research` only means it was not exposed, so probe the unfiltered endpoint
  before treating that as an authentication failure.
- HTTP 401 means the key is missing or invalid, or a wrong header name is in use.
- HTTP 429 means the unauthenticated rate limit for your network is exhausted; add an
  API key or wait before retrying.
- A trailing slash returns HTTP 404; the path must be exactly `/mcp`.
- A client that defaults to SSE needs Streamable HTTP set explicitly, as with
  OpenClaw's `transport` field.
- `?tools=web_search,web_research` replaces the default tool list, so name every
  tool the client should see; an unknown name returns HTTP 400.
- Override settings go in the `x-parallel-mcp-config` header, require credentials,
  and apply to every call on the connection.

Official references: [MCP server](https://docs.parallel.ai/integrations/mcp),
[installation](https://docs.parallel.ai/integrations/mcp/installation), and
[quickstart](https://docs.parallel.ai/integrations/mcp/quickstart).

### API

Direct API integrations use these primary endpoints:

| Purpose | Endpoint |
|---|---|
| Search | `POST https://api.parallel.ai/v1/search` |
| Extract / fetch URLs | `POST https://api.parallel.ai/v1/extract` |
| Synchronous research answer | `POST https://api.parallel.ai/v1/responses` |
| Asynchronous deep research | `POST https://api.parallel.ai/v1/tasks/runs` |
| Task result | `GET https://api.parallel.ai/v1/tasks/runs/{run_id}/result` |

Never commit API keys. Use environment variables or the host secret store.

## Skill installation

For agents that support the `.agents/skills` convention, copy or reference the whole skill folder, including `SKILL.md` and its `references/`:

```text
.agents/skills/parallel-general-research/
```

For other agent hosts, copy the whole folder when the host supports file access. If the host accepts only one instruction file, do not import `SKILL.md` alone: merge the relevant `references/*.md` contents into that copy or adapt the links to accessible URLs/files first.

Two references matter most when adopting this pipeline under a different AI:

- [`references/user-taste-profile.md`](.agents/skills/parallel-general-research/references/user-taste-profile.md) — the personalization layer: output language rules, formal prose-essay style, interpretive depth, Cantonese homophone input correction, and evidence taste. It exists so that any agent using this repository reproduces the owner's thinking logic and language taste rather than generic assistant output.
- [`references/retrieval-routing.md`](.agents/skills/parallel-general-research/references/retrieval-routing.md) — when to use a host-native search engine, when to pay for Parallel, and the three-layer fusion pattern (free orientation → paid deep investigation → free verification), with Parallel's documented strengths and benchmarks.

## Kilo setup

The repository root holds a project config, `kilo.json`, so Kilo sessions started in
this checkout load the skill and the repository instructions:

```json
{
  "instructions": ["AGENTS.md"],
  "skills": [".agents/skills"]
}
```

- `skills` points at the directory that holds `parallel-general-research/`; Kilo also
  discovers `.agents/skills/<name>/SKILL.md` automatically.
- The Parallel MCP server is deliberately not checked in. Kilo treats project config
  as untrusted and drops MCP headers containing `{env:...}` or `{file:...}`. Add
  `parallel` to `$XDG_CONFIG_HOME/kilo/kilo.json` once (normally
  `~/.config/kilo/kilo.json`), following [MCP](#mcp), with `PARALLEL_API_KEY` exposed
  by the environment or secret store used to launch Kilo; verify it with
  `kilo mcp list`.
- Without an MCP server the skill falls back to the direct Parallel API when
  `PARALLEL_API_KEY` is set, so research still works; `web_research` needs MCP with a
  key or OAuth sign-in.
- `.kilo/command/research.md` adds `/research <question>`, which drives the skill.

Kilo reloads agents, skills and MCP servers when config files change; no restart is
needed. Never commit the key itself — the config reads it from the environment.

## Intended research workflow

Use the skill for Bible study, theology, psychology, history, education, culture, news, public affairs, and other general knowledge research. The expected pattern is:

```text
understand purpose → plan subquestions → search bilingually → read authoritative sources → cross-check → synthesize in the selected language → cite and state uncertainty
```

The agent should not blindly paste a generated research answer. It should inspect citations, verify load-bearing claims, and independently synthesize the final response.

For contested academic or historical questions, the skill uses a deep-research scaffold inspired by high-quality Gemini-style reports: frame the object before the controversy, reconstruct how expert positions evolved, group independent evidence clusters, compare the strongest opposing cases, assess new empirical methods separately, and finish with a cumulative confidence-weighted evaluation.

## Cost awareness

Parallel pricing is usage-based. Prefer lower-cost search or low/medium Responses effort for ordinary questions; reserve high effort or Task API deep research for genuinely broad or complex reports. When exposed by the MCP, exact cost metadata in `_meta["parallel/usage"]` overrides estimates.

See current pricing: <https://docs.parallel.ai/getting-started/pricing>
