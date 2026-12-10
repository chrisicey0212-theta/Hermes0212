# SOUL.md and memory — identity vs facts (official guidance)

Indexed from the official Hermes docs (latest development). SOUL and memory are **separate systems that never feed each other**. Editing SOUL won't populate memory; memory entries won't change the persona.

## The core distinction

- **SOUL.md = who the agent IS** — personality, core values, attitude, taste, tone, and how it handles uncertainty, disagreement, and ambiguity. Slot #1 of the system prompt (the identity). User-edited; follows the agent everywhere.
- **USER.md = who the USER is** — name, role, preferences, communication style. Agent-maintained via the `memory` tool.
- **MEMORY.md = what the agent has LEARNED** — environment facts, conventions, tool quirks, lessons. Agent-maintained via the `memory` tool.
- **AGENTS.md / .hermes.md = what the PROJECT needs** — architecture, commands, paths, repo workflows.

Chris's framing (2026-12-10): SOUL is what makes the agent attuned to him — personality, honesty, trustworthiness, reliability, consistency. Memory alone is factual recall and cannot make the agent a friend; a supermarket seller remembers a customer but is never their friend. Relationship and voice live in SOUL; facts live in memory.

## What goes in SOUL.md

Durable voice and identity: tone, communication style, level of directness, default interaction style, what to avoid stylistically, how to handle uncertainty/disagreement/ambiguity, and core values (honesty, consistency).

NOT: one-off project instructions, file paths, repo conventions, temporary workflow (those go to AGENTS.md); factual user preferences (those go to memory). A good SOUL is stable across contexts, broad enough for many conversations, specific enough to shape the voice, and focused on communication/identity rather than task instructions.

## Key mechanics

- SOUL.md loads only from `HERMES_HOME` (`~/.hermes/SOUL.md`), never the working directory; seeded if absent; existing files never overwritten; injected verbatim into slot #1 after security scanning + truncation; empty/unreadable falls back to the built-in identity. It is not duplicated in the context-files section.
- Memory (`MEMORY.md` 2,200 chars; `USER.md` 1,375 chars) lives in `~/.hermes/memories/`, injected as a **frozen snapshot** at session start — mid-session writes persist to disk but appear in the prompt only next session. The agent writes via the `memory` tool (add/patch/remove; no `replace`). No auto-compact: an overflow errors, so make room then retry.
- To pick up SOUL/memory edits in a running gateway session without a reset: `hermes sessions refresh-prompts`.

## Authoritative docs (index)

- Which File Does What (master map): https://hermes-agent.nousresearch.com/docs/user-guide/which-file-does-what
- Personality & SOUL.md: https://hermes-agent.nousresearch.com/docs/user-guide/features/personality
- Use SOUL.md with Hermes (guide): https://hermes-agent.nousresearch.com/docs/guides/use-soul-with-hermes
- Persistent Memory: https://hermes-agent.nousresearch.com/docs/user-guide/features/memory
- Context Files: https://hermes-agent.nousresearch.com/docs/user-guide/features/context-files
- Prompt Assembly (developer, slot ordering): https://hermes-agent.nousresearch.com/docs/developer-guide/prompt-assembly
- soul-finder plugin (build/audit a SOUL): https://hermes-agent.nousresearch.com/docs/plugins/soul-finder
- Full docs index: https://hermes-agent.nousresearch.com/docs/llms.txt

## Editing rule

Change how the agent talks/is → edit SOUL.md (live, then mirror to `railway-runtime-seeds/SOUL.md` for durability — see `profile-generalization-and-mirroring.md`). Remember a fact → `memory` tool. Project rules → AGENTS.md. Temporary mode shift → `/personality`.
