# Native MCP Client

Hermes Agent has a built-in MCP client that connects to MCP servers at startup, discovers their tools, and makes them available as first-class tools the agent can call directly. No bridge CLI needed -- tools from MCP servers appear alongside built-in tools like `terminal`, `read_file`, etc.

## When to Use

Use this whenever you want to:
- Connect to MCP servers and use their tools from within Hermes Agent
- Add external capabilities (filesystem access, GitHub, databases, APIs) via MCP
- Run local stdio-based MCP servers (npx, uvx, or any command)
- Connect to remote HTTP/StreamableHTTP MCP servers
- Have MCP tools auto-discovered and available in every conversation

For ad-hoc, one-off MCP tool calls from the terminal without configuring anything, see the `mcporter` skill instead.

## Prerequisites

- **MCP Python dependencies** — included in the standard PM install through the `all` extra. Use PM to add the `mcp` extra.
- **Node.js** -- required for `npx`-based MCP servers (most community servers)
- **uv** -- required for `uvx`-based MCP servers (Python-based servers)

Install the MCP SDK:

```bash
python -c "import pm; pm.sync_venv(['mcp'], explicit=True)"
```

## Adding Servers — use the CLI, never hand-edit config.yaml

`hermes mcp add` is the supported path: it writes the `mcp_servers` entry, keeps header/PAT auth out of `config.yaml`, and can test the connection before any restart.

```bash
hermes mcp add github --url https://api.githubcopilot.com/mcp/ --auth header
hermes mcp list              # registered?  (alias: ls)
hermes mcp test github       # connect + discover tools
hermes mcp catalog           # Nous-approved catalogue
hermes mcp install <name>    # one-click install from that catalogue
hermes mcp configure github  # toggle which tools are exposed
hermes mcp login github      # OAuth servers: force re-auth
```

`add` flags: `--url` (HTTP) xor `--command` + `--args` (stdio), `--env KEY=VALUE` for stdio secrets, `--auth oauth|header`, `--connect-timeout`.

**Newly added servers do not appear in an already-running session until it reloads.** Two paths, no redeploy needed: an open chat session can run `/reload-mcp` (the `add` command prints this hint), or start a new session. On a hosted deployment a redeploy also works but is the slowest option. Tools appear as `mcp_<server>_<tool>`; a server that is configured but never connected silently contributes no tools (no chat-level error), so check startup logs and `hermes mcp list` before debugging the tool call.

A full process restart IS required for anything read once at boot rather than on tool discovery — notably the built-in web-search provider, which auto-detects `PARALLEL_API_KEY`/`EXA_API_KEY`/etc. from the environment at startup. Add the key to `.env` while the gateway is running and native `web_search` keeps using the previous backend (or the keyless free tier) until the process restarts; the MCP server for the same provider works as soon as MCP reloads.

### Headless / non-interactive adds (no token through chat)

`hermes mcp add` prompts twice: "Does this server require authentication?" and "Enable all N tools?". With `--auth header` it looks up `MCP_<NAME>_API_KEY` in `.env` and only prompts for a token when that key is absent — so seed the variable first and the secret never has to be typed or pasted anywhere visible:

```bash
# 1. put the token in .env under the name the CLI expects
#    server 'parallel' -> MCP_PARALLEL_API_KEY ; server 'github' -> MCP_GITHUB_API_KEY
# 2. add the server; answer Y to both prompts
hermes mcp add parallel --url https://mcp.parallel.ai/mcp --auth header
```

Driving it from an agent: run with `background=true, pty=true` and answer with `process_manage(action="submit")`, because the prompts are blocking stdin line reads with no stdin when `pty` is off. `config.yaml` then stores only `Authorization: Bearer ${MCP_<NAME>_API_KEY}`; the secret stays in `.env`. Verify without restarting anything with `hermes mcp test <name>` (connects, discovers, exits) and `hermes mcp list` (shows `all` or `N selected` per server).

An API key or token in the environment is **not** a connector: `hermes mcp list` stays empty until an `mcp_servers` entry exists. If a user says they "set up" a provider, check both the key and the server entry before concluding anything is wired.

### Tool-count economy — whitelist, don't enable all

A host serves whatever `list_tools()` returns; GitHub's remote server alone advertises 46 tools. Every tool's schema is injected into the context of every turn, so enabling all of a large server costs thousands of tokens per message for operations the CLI already covers. The `add` wizard's "Enable all" is the convenient choice, not the right one for servers that expose dozens of tools.

```yaml
mcp_servers:
  github:
    tools:
      include: [search_code, search_repositories, pull_request_read, create_pull_request]
```

Rules: `tools.include` is a whitelist applied at registration (globs allowed, `[]` registers nothing, include beats `tools.exclude`); it is evaluated when tools register, so apply it in the same pass as `add`, and re-check with `hermes mcp list`. Set it programmatically through `hermes_cli.config.load_config`/`save_config` rather than hand-editing YAML, and note `hermes mcp test` still prints the server's full list — that is discovery, not the registered set.

### Quick Start (direct config, for reference)

Add MCP servers to `~/.hermes/config.yaml` under the `mcp_servers` key:

```yaml
mcp_servers:
  time:
    command: "uvx"
    args: ["mcp-server-time"]
```

Restart Hermes Agent. On startup it will:
1. Connect to the server
2. Discover available tools
3. Register them with the prefix `mcp_time_*`
4. Inject them into all platform toolsets

You can then use the tools naturally -- just ask the agent to get the current time.

## Configuration Reference

Each entry under `mcp_servers` is a server name mapped to its config. There are two transport types: **stdio** (command-based) and **HTTP** (url-based).

### Stdio Transport (command + args)

```yaml
mcp_servers:
  server_name:
    command: "npx"             # (required) executable to run
    args: ["-y", "pkg-name"]   # (optional) command arguments, default: []
    env:                       # (optional) environment variables for the subprocess
      SOME_API_KEY: "value"
    timeout: 120               # (optional) per-tool-call timeout in seconds, default: 120
    connect_timeout: 60        # (optional) initial connection timeout in seconds, default: 60
```

### HTTP Transport (url)

```yaml
mcp_servers:
  server_name:
    url: "https://my-server.example.com/mcp"   # (required) server URL
    headers:                                     # (optional) HTTP headers
      Authorization: "Bearer sk-..."
    timeout: 180               # (optional) per-tool-call timeout in seconds, default: 120
    connect_timeout: 60        # (optional) initial connection timeout in seconds, default: 60
```

### All Config Options

| Option            | Type   | Default | Description                                       |
|-------------------|--------|---------|---------------------------------------------------|
| `command`         | string | --      | Executable to run (stdio transport, required)     |
| `args`            | list   | `[]`    | Arguments passed to the command                   |
| `env`             | dict   | `{}`    | Extra environment variables for the subprocess    |
| `url`             | string | --      | Server URL (HTTP transport, required)             |
| `headers`         | dict   | `{}`    | HTTP headers sent with every request              |
| `timeout`         | int    | `120`   | Per-tool-call timeout in seconds                  |
| `connect_timeout` | int    | `60`    | Timeout for initial connection and discovery      |

Note: A server config must have either `command` (stdio) or `url` (HTTP), not both.

## How It Works

### Startup Discovery

When Hermes Agent starts, `discover_mcp_tools()` is called during tool initialization:

1. Reads `mcp_servers` from `~/.hermes/config.yaml`
2. For each server, spawns a connection in a dedicated background event loop
3. Initializes the MCP session and calls `list_tools()` to discover available tools
4. Registers each tool in the Hermes tool registry

### Tool Naming Convention

MCP tools are registered with the naming pattern:

```
mcp_{server_name}_{tool_name}
```

Hyphens and dots in names are replaced with underscores for LLM API compatibility.

Examples:
- Server `filesystem`, tool `read_file` → `mcp_filesystem_read_file`
- Server `github`, tool `list-issues` → `mcp_github_list_issues`
- Server `my-api`, tool `fetch.data` → `mcp_my_api_fetch_data`

### Auto-Injection

After discovery, MCP tools are automatically injected into all `hermes-*` platform toolsets (CLI, Discord, Telegram, etc.). This means MCP tools are available in every conversation without any additional configuration.

### Connection Lifecycle

- Each server runs as a long-lived asyncio Task in a background daemon thread
- Connections persist for the lifetime of the agent process
- If a connection drops, automatic reconnection with exponential backoff kicks in (up to 5 retries, max 60s backoff)
- On agent shutdown, all connections are gracefully closed

### Idempotency

`discover_mcp_tools()` is idempotent -- calling it multiple times only connects to servers that aren't already connected. Failed servers are retried on subsequent calls.

## Transport Types

### Stdio Transport

The most common transport. Hermes launches the MCP server as a subprocess and communicates over stdin/stdout.

```yaml
mcp_servers:
  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/home/user/projects"]
```

The subprocess inherits a **filtered** environment (see Security section below) plus any variables you specify in `env`.

### HTTP / StreamableHTTP Transport

For remote or shared MCP servers. Requires the `mcp` package to include HTTP client support (`mcp.client.streamable_http`).

```yaml
mcp_servers:
  remote_api:
    url: "https://mcp.example.com/mcp"
    headers:
      Authorization: "Bearer sk-..."
```

If HTTP support is not available in your installed `mcp` version, the server will fail with an ImportError and other servers will continue normally.

## Security

### Environment Variable Filtering

For stdio servers, Hermes does NOT pass your full shell environment to MCP subprocesses. Only safe baseline variables are inherited:

- `PATH`, `HOME`, `USER`, `LANG`, `LC_ALL`, `TERM`, `SHELL`, `TMPDIR`
- Any `XDG_*` variables

All other environment variables (API keys, tokens, secrets) are excluded unless you explicitly add them via the `env` config key. This prevents accidental credential leakage to untrusted MCP servers.

```yaml
mcp_servers:
  github:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-github"]
    env:
      # Only this token is passed to the subprocess
      GITHUB_PERSONAL_ACCESS_TOKEN: "ghp_..."
```

### Credential Stripping in Error Messages

If an MCP tool call fails, any credential-like patterns in the error message are automatically redacted before being shown to the LLM. This covers:

- GitHub PATs (`ghp_...`)
- OpenAI-style keys (`sk-...`)
- Bearer tokens
- Generic `token=`, `key=`, `API_KEY=`, `password=`, `secret=` patterns

## Troubleshooting

### "MCP SDK not available -- skipping MCP tool discovery"

The `mcp` Python package is not installed. Install it:

```bash
python -c "import pm; pm.sync_venv(['mcp'], explicit=True)"
```

### "No MCP servers configured"

No `mcp_servers` key in `~/.hermes/config.yaml`, or it's empty. Add at least one server.

### "Failed to connect to MCP server 'X'"

Common causes:
- **Command not found**: The `command` binary isn't on PATH. Ensure `npx`, `uvx`, or the relevant command is installed.
- **Package not found**: For npx servers, the npm package may not exist or may need `-y` in args to auto-install.
- **Timeout**: The server took too long to start. Increase `connect_timeout`.
- **Port conflict**: For HTTP servers, the URL may be unreachable.

### "MCP server 'X' requires HTTP transport but mcp.client.streamable_http is not available"

The parenthesized cause, when present, is the import's own error. A transient failure (two
threads importing the SDK at once, or a dependency mid-swap during an update) is retried on the
next connect attempt, so it recovers without a restart. If the error persists, the MCP
dependencies are damaged; rebuild the recorded environment through PM:

```bash
hermes pm repair
```

### Tools not appearing

- Check that the server is listed under `mcp_servers` (not `mcp` or `servers`)
- Ensure the YAML indentation is correct
- Look at Hermes Agent startup logs for connection messages
- Tool names are prefixed with `mcp_{server}_{tool}` -- look for that pattern

### Connection keeps dropping

The client retries up to 5 times with exponential backoff (1s, 2s, 4s, 8s, 16s, capped at 60s). If the server is fundamentally unreachable, it gives up after 5 attempts. Check the server process and network connectivity.

## Examples

### Time Server (uvx)

```yaml
mcp_servers:
  time:
    command: "uvx"
    args: ["mcp-server-time"]
```

Registers tools like `mcp_time_get_current_time`.

### Filesystem Server (npx)

```yaml
mcp_servers:
  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/home/user/documents"]
    timeout: 30
```

Registers tools like `mcp_filesystem_read_file`, `mcp_filesystem_write_file`, `mcp_filesystem_list_directory`.

### Parallel (official remote server)

`https://mcp.parallel.ai/mcp` — no trailing slash (a trailing slash returns 404). Anonymous access is free but rate-limited and exposes only `web_search`, `web_fetch`, `web_decisions`, `image_search`, `find_verticals`, `search_vertical`; **`web_research` appears only with an API key or OAuth**, which is usually the whole reason to add it.

```bash
hermes mcp add parallel --url https://mcp.parallel.ai/mcp --auth header   # MCP_PARALLEL_API_KEY
```

For OAuth instead of a key use `https://mcp.parallel.ai/mcp?login` plus `hermes mcp login parallel`. A `?tools=web_search,web_research` query parameter replaces the default tool list — it is the server-side equivalent of `tools.include`. Tool results carry per-call cost in `_meta["parallel/usage"]`; read it rather than estimating.

### GitHub (official remote server)

GitHub hosts this one, so nothing runs locally. `github` is **not** in the Hermes catalogue — add it by hand:

```bash
hermes mcp add github --url https://api.githubcopilot.com/mcp/ --auth header
# at the prompt: Authorization: Bearer <fine-grained PAT>
# PAT scopes: Contents, Pull requests, Issues (read/write) on the chosen repos
```

- `--auth oauth` + `hermes mcp login github` also works, but the browser callback is awkward from a headless container/VM — prefer the PAT there.
- Append `/readonly` for read-only access, or send `X-MCP-Toolsets: repos,issues,pull_requests` as a header to trim the tool list.
- **MCP gives API-level GitHub** (issues, PR metadata, code search), not a working tree. To actually amend code, also install `gh`, `gh auth login`, `gh repo clone owner/repo`, then edit/test/commit and `gh pr create`. Set up both and tell the user why they are complementary.
- The stdio `@modelcontextprotocol/server-github` npx package is archived upstream — use it only for air-gapped setups.

```yaml
mcp_servers:
  github:
    url: "https://api.githubcopilot.com/mcp/"
    headers:
      Authorization: "Bearer ghp_xxxxxxxxxxxxxxxxxxxx"
```

Registers tools like `mcp_github_list_issues`, `mcp_github_create_pull_request`, etc.

### Remote HTTP Server

```yaml
mcp_servers:
  company_api:
    url: "https://mcp.mycompany.com/v1/mcp"
    headers:
      Authorization: "Bearer sk-xxxxxxxxxxxxxxxxxxxx"
      X-Team-Id: "engineering"
    timeout: 180
    connect_timeout: 30
```

### Multiple Servers

```yaml
mcp_servers:
  time:
    command: "uvx"
    args: ["mcp-server-time"]

  filesystem:
    command: "npx"
    args: ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/allowed/dir"]

  github:
    url: "https://api.githubcopilot.com/mcp/"
    headers:
      Authorization: "Bearer ghp_xxxxxxxxxxxxxxxxxxxx"

  company_api:
    url: "https://mcp.internal.company.com/mcp"
    headers:
      Authorization: "Bearer sk-xxxxxxxxxxxxxxxxxxxx"
    timeout: 300
```

All tools from all servers are registered and available simultaneously. Each server's tools are prefixed with its name to avoid collisions.

## Sampling (Server-Initiated LLM Requests)

Hermes supports MCP's `sampling/createMessage` capability — MCP servers can request LLM completions through the agent during tool execution. This enables agent-in-the-loop workflows (data analysis, content generation, decision-making).

Sampling is **enabled by default**. Configure per server:

```yaml
mcp_servers:
  my_server:
    command: "npx"
    args: ["-y", "my-mcp-server"]
    sampling:
      enabled: true           # default: true
      model: "gemini-3-flash" # model override (optional)
      max_tokens_cap: 4096    # max tokens per request
      timeout: 30             # LLM call timeout (seconds)
      max_rpm: 10             # max requests per minute
      allowed_models: []      # model whitelist (empty = all)
      max_tool_rounds: 5      # tool loop limit (0 = disable)
      expose_client_tools: false # advertise extended sampling.tools capability
      log_level: "info"       # audit verbosity
```

Servers can also include `tools` in sampling requests for multi-turn tool-augmented workflows. The `max_tool_rounds` config prevents infinite tool loops. Hermes does not advertise the extended `sampling.tools` client capability unless `expose_client_tools: true` is set, because some strict MCP servers reject unknown sampling sub-capabilities during initialization. Most servers only need normal sampling; enable `expose_client_tools` only for servers that explicitly support sampling tool callbacks. Per-server audit metrics (requests, errors, tokens, tool use count) are tracked via `get_mcp_status()`.

Disable sampling for untrusted servers with `sampling: { enabled: false }`.

## Notes

- MCP tools are called synchronously from the agent's perspective but run asynchronously on a dedicated background event loop
- Tool results are returned as JSON with either `{"result": "..."}` or `{"error": "..."}`
- The native MCP client is independent of `mcporter` -- you can use both simultaneously
- Server connections are persistent and shared across all conversations in the same agent process
- Adding or removing a server needs `/reload-mcp` in the live session, a new session, or a redeploy — not a chat-level restart of the conversation
