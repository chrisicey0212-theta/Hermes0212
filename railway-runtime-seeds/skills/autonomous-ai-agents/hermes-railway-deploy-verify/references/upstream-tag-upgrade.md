# Absorbing a new upstream Hermes tag into the home repo

The home repo vendors a pinned upstream core behind the Railway wrapper (Dockerfile, start.sh, server.py, template_helpers/, railway-source.json). A version bump = new upstream tag absorbed as a reviewed branch+PR, never a source switch.

## 1. Triage the release before touching code
Fetch the release notes via GitHub API (token: `GITHUB_TOKEN` in `/data/.hermes/.env`):
`GET /repos/NousResearch/hermes-agent/releases/tags/<tag>`

The body can be ~100k chars. Do not paste it — extract programmatically:
- `^#{1,3} ` → section map.
- Inside "✨ Highlights": `^- \*\*(.+?)\*\*` → the bold lead-ins ARE the feature list.
- The "⚠️ Upgrade notes" section verbatim → this is the breakage checklist.
- Strip `[#N](…)` PR links and contributor credits before quoting anything back.

Check `/releases?per_page=15`: a milestone release rolls up intermediate patch tags (so it documents more than the headline features). When the user asks "what's major since <old tag>", rank the highlights by relevance to THIS deployment — self-host Telegram gateway, Railway volume, mobile dashboard, token cost — not by upstream ordering.

## 2. Turn upgrade notes into a breakage checklist
Every upgrade-note item is a candidate wrapper break: moved/removed modules, platform extras leaving core, webhook-signature changes, slash-command renames, default-behavior flips (dashboard sessions, subagent step caps), packaging changes (bundled Chromium, app-version bumps). Map each item to a grep in step 4 before building.

## 3. Swap the core tree, keep the wrapper
`git fetch upstream tag <tag>` in the clone; replace the vendored core subtrees (see the SKILL.md step 2 list) with the tag's trees; leave operator wrapper files untouched. Re-apply the wrapper pins and bump the pin in `railway-source.json` + `ARG HERMES_REF` together.

## 4. Re-grep the wrapper for every moved import
The wrapper and template_helpers import core modules by path; upstream renames them silently. Real moves seen in a milestone bump: terminal tooling → `terminal_backends.local`, memory-provider selection → `memory_provider_migration` (+ `left_core_migration`); a platform extra (`dingtalk`) removed from `pm/extras.py`; a bundled plugin added (`nemo_relay`); Chromium app-version bumped. A stale import passes the image build and fails at container boot — grep, then boot locally.

## 5. Local gates before the PR
Regenerate `uv.lock`; full local test suite green; boot the gateway against a scratch profile and hit `/health` so import errors surface locally, not as a Railway crash-loop. Confirm the SQLite/Chromium expectations still match the release notes.

## 6. PR → deploy → verify live
Merge the PR; Railway rebuilds from the home repo. Watch the deploy to SUCCESS. The new image restarts the gateway itself (Hermes restarts politely once the current turn ends) — expect one reconnect. Verify: version stamp reports the new tag, `/health` ok, dashboard serving, volume intact (memory/SOUL/operator skills/config present).

## Pitfalls
- A milestone release body is mostly PR credits and contributor lists; extract headings + bold bullets first so you summarize features, not parser noise.
- The Highlights section is what upstream markets; Upgrade notes is where the wrapper breaks. Read both, act on the notes.
- Confirm each moved module path exists in the checked-out tree before writing the pin — a failed import discovered at deploy time costs a crash-loop and a redeploy, not just an edit.
