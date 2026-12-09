# Firecrawl CLI — install and verify

The command below installs the Firecrawl CLI, the core CLI skills, and the workflow skills. When CLI authentication is missing, it opens browser auth so the human can sign in or create an account.

```bash
npx -y firecrawl-cli@latest init --all --browser
```

`--all` runs initialization non-interactively for every detected agent. Use `--skip-install` for an existing CLI and `--skip-auth` for working CLI credentials. `--skip-skills` and `--agent <name>` are also available. See `firecrawl init --help`.

This gives you:

- **CLI tools:** `firecrawl search`, `firecrawl scrape`, `firecrawl interact`, `firecrawl parse`, `firecrawl monitor`, `firecrawl research`, `firecrawl developer`, `firecrawl doctor`, and more
- **CLI skills** ([firecrawl/cli](https://github.com/firecrawl/cli)): teach the agent how to drive the Firecrawl CLI during its own session: which command to run, when to scrape vs search vs interact, how to chain results, and how to recover when a job fails. Use these when the agent itself needs web data right now.
- **Workflow skills** ([firecrawl/firecrawl-workflows](https://github.com/firecrawl/firecrawl-workflows)): turn Firecrawl web data into finished deliverables such as research briefs, SEO audits, lead lists, QA reports, knowledge bases, and design clones. Use these when the agent's job is to produce a finished artifact, not raw extraction or product code.
- **Browser auth:** walks the human through sign-in or account creation

Verify the CLI from the agent's command environment before using it:

```bash
mkdir -p .firecrawl
firecrawl --status
firecrawl scrape "https://firecrawl.dev" -o .firecrawl/install-check.md
```

Caveats:

- The init command does not register MCP servers or connect ChatGPT and Claude accounts.
- A local CLI install does not cover separate containers or hosted sessions; verify the CLI in each execution environment.
- MCP authorization does not authenticate the CLI; CLI login is separate (`firecrawl login --browser`).
- On the Hermes Railway host the CLI is not installed by default; MCP tools and REST are the working paths. Install only when the user asks.
