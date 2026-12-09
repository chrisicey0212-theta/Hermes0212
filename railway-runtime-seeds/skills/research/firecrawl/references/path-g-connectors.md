# Path G: Native MCP Connections

Use this path to add Firecrawl's official ChatGPT/Codex plugin, Claude connector, or Grok Bot plugin. It works without a terminal or CLI install. Installing CLI skills or configuring a coding agent's MCP server does not connect any of these accounts.

| Platform | Native installation link |
| --- | --- |
| ChatGPT/Codex | [Add Firecrawl to ChatGPT](https://chatgpt.com/plugins?q=firecrawl) |
| Claude | [Add Firecrawl to Claude](https://claude.ai/directory/connectors/firecrawl) |
| Grok Bot | [Add Firecrawl to Grok Bot](https://x.ai/bot/plugin/789) |

Set up the active platform and reuse a working connection. Include other platforms only when requested.

For each platform:

1. Prefer supported plugin-management tools or client setup commands. When native installation requires UI, give the human its official installation link from Install and the remaining add/connect step. Use computer use for that step when the user requests a walkthrough.
2. Select the official Firecrawl listing and use its add/connect action. Let the human complete platform sign-in and Firecrawl authorization when prompted, including selecting their Firecrawl team.
3. Return to the platform and confirm Firecrawl is connected. Enable or select it in a conversation if the platform requires that step. If its tools do not appear, start a new conversation or reload the client before testing.
4. Run a Firecrawl search for the latest Firecrawl release notes through the platform's tools when accessible. Confirm it succeeds and returns source URLs before marking that platform ready. If the connection is installed but its session cannot be tested, report verification as pending; do not ask the human to run a separate health check.

An installed app or connected account does not prove that a coding session has its tools. Verify the native tools in the intended session. Claude Code can inherit Claude account connectors with supported subscription sign-in; check `/mcp` before adding a separate server. API-key sign-in does not inherit those connectors. See [Claude Code MCP](https://code.claude.com/docs/en/mcp#use-mcp-servers-from-claude-ai). The Firecrawl [Claude Code marketplace plugin](https://github.com/firecrawl/firecrawl-claude-plugin) provides CLI skills; installing it does not configure an MCP connection.

Use the native listing's connection flow. Do not substitute a generic MCP URL or put an API key into an installation link; the [Claude directory](https://claude.com/connectors/firecrawl) connector uses the dedicated `https://mcp.firecrawl.dev/v2/mcp-search` resource.

If a platform requires sign-in, workspace access, or an unavailable installation control, report that platform as pending with its link and the exact remaining step. Continue with other interfaces in scope and report each result separately. CLI authentication alone does not prove any of these connections is installed.

Current setup reference: [Firecrawl MCP: ChatGPT and Claude](https://docs.firecrawl.dev/mcp-server/oauth#chatgpt-and-claude).
