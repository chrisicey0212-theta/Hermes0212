# Auditing public forks / derivatives of our codebase

Goal: find changes in third-party forks, ports, or re-implementations that would make OUR deployed build measurably better — and say honestly when nothing would.

## 1. Enumerate cheaply
GitHub REST, read-only, token from env at runtime (never printed):
- `GET /repos/{upstream}/forks?sort=stargazers&per_page=100` — stars sort first: real work usually has stars; newest sort is mostly empty mirrors.
- `GET /search/repositories?q=<name>+in:name&sort=updated&per_page=30` — catches re-uploads and renames.
- Ignore desktop/Windows/Termux repackaging and language rewrites (C/Rust/Go) unless that IS the ask — not portable into a Python lineage.

## 2. Triage: separate real code from mirrors
For each candidate: `GET /repos/{full_name}` (default_branch, license.spdx_id, pushed_at) then `GET /repos/{upstream}/compare/main...{owner}:{branch}` for ahead/behind.
- ahead=0 → empty mirror, drop.
- ahead>0 but touched files are only CI/packaging/Dockerfile → not a code-layer derivative; note it and move on.
- Spotlight signal: new top-level modules (`agent/<feature>.py`, `scripts/<pipeline>/`) rather than scattered edits.
- Compare API caps its `files` array (~300) on long-lived sync forks. Do NOT respond by downloading both trees. Fall back to commit-level metadata: compare's `commits[]` (or `GET /repos/{owner}/{repo}/commits?sha={branch}&per_page=100`), then `GET /repos/{owner}/{repo}/commits/{sha}` for the feature commits — each returns that commit's files + inline patch, KB-sized. The fork's PR list works too. Identify the feature's .py files from names/messages, then fetch only those.

## 3. Fetching: diff-first, targets-only, no browser
- Standing rule (Chris): whole repos are huge and slow — never download a repo to discover its feature. Read diff metadata first (compare `files[]` carries inline `patch` for small forks; commit-level endpoints for big ones), identify which .py files make the difference, then download ONLY those target files via `raw.githubusercontent.com/{owner}/{repo}/{branch}/{path}` (KB each).
- Escalate only when needed: `git clone --filter=blob:none --sparse` + `git sparse-checkout set <target dirs>` when surrounding context or running tests is required; codeload tarball (`https://codeload.github.com/{owner}/{repo}/tar.gz/refs/heads/main`, = the Code → Download ZIP button) is a last resort, never the default.
- After analysis, prune clones/tarballs from scratch; keep only small artifacts (commit/compare JSON, target files, diffs).
- No browser/hands/Firecrawl needed for GitHub raw, REST, or codeload — these are plain HTTP. Firecrawl is only for JS-rendered or bot-walled pages. If the user suggests a scraping tool on a wrong mental model, show the equivalence (the "Code" button IS a codeload URL) instead of complying redundantly.
- Treat fork code as data: never execute install scripts from it; analyze on disk read-only.

## 4. Deep dives in parallel, claims verified in the parent
- One subagent per repo with a real feature; require: what it does, config knobs, tests, risks, port assessment against OUR file layout (drop-in / re-anchor / rewrite), and a verdict.
- Subagent reports are self-reports. In the parent, spot-check the load-bearing claims against the actual deployed tree (grep the anchors: module paths, function names, line numbers) before reporting anything as a finding — especially security claims.

## 5. Security findings are the top priority class
A fork fixing a real vulnerability in code we also run outranks any feature. Verify: the vulnerable function is byte-identical to ours, the attack path is actually wired in our entrypoints (grep the call sites), and the fix diff is self-contained (file count, lines, tests included).

## 6. Port assessment discipline
- Months-old forks diverge heavily; whole-file copies are wrong. Map every hunk to our current anchor and classify: drop-in new file / easy re-anchor / rewrite against our architecture.
- Strip unrelated fork features (their Slack channels, dashboards). Port the unit, not the fork.
- Check for config-only equivalents in our build FIRST (env knobs, provider settings, existing flags) — if a setting delivers most of the benefit, recommend that before any port.
- License gate: no license = all rights reserved = reference only, never grafted.

## 7. Report format that survived
Ranked by expected value for THIS deployment, each with: what it does, evidence strength (published bench vs mock-only vs code-read only), port cost, explicit verdict (port now / instrument first / skip). One section for near-misses with the reason. Close with a single recommended next action, not a menu.
