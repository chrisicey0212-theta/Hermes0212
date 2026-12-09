# Vetting external repos before absorbing them

Use when the user asks which public repos to adopt, follow, or copy from, or whether an external tool (memory companion, code graph, web UI, deploy template) is worth adding to our Hermes stack.

## 1. Proof of activity — count commits, never trust `pushed_at`

`pushed_at` and star counts are not maintenance proof: a fork re-sync or a trivial push shows today's date. Count real cadence over the last 30 days:

```
GET /repos/{owner}/{repo}/commits?since=<today-30d>T00:00:00Z&per_page=100
```

`len(result) >= 100` = very active (the list is capped, so report it as `100+`); single digits over 30 days = low cadence regardless of stars. Also pull `language`, `license.spdx_id`, and `open_issues_count` from `GET /repos/{owner}/{repo}`.

## 2. Licence gate

`license.spdx_id == null` (no LICENCE file) means all rights reserved — reference only; do not copy code into our repo without permission. Permissive (`MIT`, `Apache-2.0`) can be absorbed. Flagship-but-unlicensed deploy templates are still reference-only even when on-target.

## 3. Rank by fit to OUR usage, not stars

Our usage: mobile-only access, Railway self-host, Telegram, custom Qwen endpoint (OpenRouter banned), memory/skills-heavy, research + data analysis + code review. Useful categories:

- Web/mobile front-ends for the agent — directly addresses mobile-only access.
- Opinionated config/skills "brain" repos — borrow routing and skill structure.
- Research-automation derivatives — autonomous research / self-update loops.
- Code knowledge graph / MCP servers — code review aid; usable only if it exposes a plain MCP server (agent-agnostic).
- Railway deploy templates — deploy reference; usually no licence.
- Memory companions — see rule 4; usually redundant for us.

## 4. Companion memory tools: verify adapter + provider, not the name

A "Claude-branded" tool is often multi-agent; the name is not a lock-in (claude-mem supports Claude Code, Codex, Cursor, OpenCode + others, and its observer can run on a self-supplied OpenRouter/Gemini key with account sign-in skippable via `CLAUDE_MEM_ONLINE_OPTIN=false`). Before recommending one, check:

1. An adapter/hook exists for OUR agent — recording is per-agent (e.g. `src/cli/adapters/`); an unlisted agent gets search-only or nothing.
2. The LLM provider list includes our endpoint (custom Qwen); OpenRouter is banned for this user.
3. It does not duplicate built-in capability — Hermes already has persistent memory, skill learning and FTS5 session search, so external memory layers are usually redundant.

## 5. Absorption path

Anything kept is cherry-picked into the operator repo via branch+PR, then deployed by the existing Railway service from that repo. Never switch the service source to the third-party repo (see SKILL.md).
