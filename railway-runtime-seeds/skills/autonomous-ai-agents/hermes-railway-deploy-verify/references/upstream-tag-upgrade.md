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

Classify size by the compare, never the version label: `GET /repos/NousResearch/hermes-agent/compare/{pin}...{newtag}` → `ahead_by`, `total_commits`, `len(files)`. A "patch"-labelled tag can be a milestone rollup (thousands of files, hundreds of PRs). When the release body has no Upgrade-notes/Highlights (upstream sometimes defers them to the next milestone), the compare + wrapper re-grep + local boot ARE the breakage checklist — do not skip triage because notes are absent.

## 2. Turn upgrade notes into a breakage checklist
Every upgrade-note item is a candidate wrapper break: moved/removed modules, platform extras leaving core, webhook-signature changes, slash-command renames, default-behavior flips (dashboard sessions, subagent step caps), packaging changes (bundled Chromium, app-version bumps). Map each item to a grep in step 4 before building.

## 3. Swap the core tree, keep the wrapper
`git fetch upstream tag <tag>` in the clone; replace the vendored core subtrees (see the SKILL.md step 2 list) with the tag's trees; leave operator wrapper files untouched. Re-apply the wrapper pins and bump the pin in `railway-source.json` + `ARG HERMES_REF` together.

### 3b. When `main` shares NO git history with upstream (tree-level 3-way absorb)
The home tree was restored from a volume backup, so `git merge-base main <tag>` finds no common ancestor — merge/rebase are impossible. Absorb at the TREE level instead (proven on v1.0.0→v1.0.1):
1. Logical base = the currently-pinned tag; ours = `main` tree; theirs = new tag tree. Enumerate each tree with `git ls-tree -r <ref>` (path→blob SHA).
2. Classify every path by the 3-way SHA comparison: **take-theirs** (base==ours, theirs differs), **delete** (in base+ours, gone in theirs), **keep-ours** (operator-only or operator-modified overlay), **three-way** (both sides changed).
3. Bulk apply on a fresh branch: `git checkout <tag> -- <take-theirs paths>` + `git rm <delete paths>`; leave keep-ours untouched; for three-way paths write base/ours/theirs copies and `git merge-file -p ours base theirs`.
4. Reconcile conflicts by policy: operator wrapper (Dockerfile, .env.example) = keep operator; CI workflows = delete ALL but `railway-validation.yml`; README = combine operator advisory + upstream lines; pyproject/.dockerignore = clean 3-way; `uv.lock` = regenerate via `uv lock` (never hand-merge).
5. Verify the vendored core is byte-identical to the tag except the recorded operator patches: `git diff --name-only <tag> -- agent/ gateway/ hermes_cli/ pm/ persistence/ plugins/ providers/ web/ ui-tui/ skills/ cron/ tools/` should list ONLY the operator-patched core files (operator-owned skills/ content may also differ — that is expected, not core code).
6. For each operator core patch, confirm upstream left that file unchanged base→theirs (`git diff --stat <base> <tag> -- <file>` empty) so the whole-file carry clobbers no upstream improvement, and that any imports the patch uses are present.

## 4. Re-grep the wrapper for every moved import
The wrapper and template_helpers import core modules by path; upstream renames them silently. Real moves seen in a milestone bump: terminal tooling → `terminal_backends.local`, memory-provider selection → `memory_provider_migration` (+ `left_core_migration`); a platform extra (`dingtalk`) removed from `pm/extras.py`; a bundled plugin added (`nemo_relay`); Chromium app-version bumped. A stale import passes the image build and fails at container boot — grep, then boot locally.

## 5. Local gates before the PR
Regenerate `uv.lock`; full local test suite green; boot the gateway against a scratch profile and hit `/health` so import errors surface locally, not as a Railway crash-loop. Confirm the SQLite/Chromium expectations still match the release notes.

Run the gate through `scripts/run_tests.sh <paths> -q` after `source ./activate` (never bare pytest — the runner isolates per file and prints `=== Summary: N files, X tests passed, Y failed ===`). `ls` every path you pass it first: a path that does not exist makes the runner abort before any test and emit **no Summary line at all**, which reads exactly like a clean run. Gate on the `=== Summary:` line, never on the command's exit status — in a piped gate (`| grep … | head …`) the exit code is the last stage's, not the runner's, so a dead gate still returns 0. When delegating the gate to a child, hand it the verified path list; a child given a loose instruction invents plausible test filenames and reports an empty run as a pass. Baseline comparison has the same trap in reverse: a MAJOR absorb ADDS test files that do not exist at the baseline ref. Filter the failed-file list with `git cat-file -e HEAD:<path>` before passing it to the baseline runner — one absent path aborts the whole run with `error: no such test path` (exit 2, no `=== Summary`), which reads exactly like a clean baseline. Verified on the v1.0.3 gate (2026-12-13): 29 failed files → 21 present at baseline after filtering.

## 6. PR → deploy → verify live
Merge the PR; Railway rebuilds from the home repo. Watch the deploy to SUCCESS. The new image restarts the gateway itself (Hermes restarts politely once the current turn ends) — expect one reconnect. Verify: version stamp reports the new tag, `/health` ok, dashboard serving, volume intact (memory/SOUL/operator skills/config present).

## Pitfalls
- **The byte-identical-core diff must equal a recorded operator-patch INVENTORY, not merely "only patched files listed".** Keep the expected list of operator-patched core paths. A patch that silently vanishes during a conflict merge is as much a defect as an unexpected file appearing, and the diff alone cannot tell you which happened — compare the diff set against the inventory in both directions.
- **After a bulk delete, a grep hit on a deleted path is not evidence of breakage.** Hits survive in files that were themselves deleted, in docstrings, and in string literals. Resolve every hit with a real `ast`/import pass and classify each as live reference vs false positive before reporting a broken import; shipping raw grep counts as breakage sends the next step chasing ghosts.
- **A new upstream package subtree does not ship unless packaging matches it.** Upstream replacing loose modules with a package (e.g. `tools/file_*` → `tools/builtin/files/`) builds fine and then fails at container-boot import when the wheel omits it. Check `[tool.setuptools.packages.find] include` carries a `<parent>.*` glob covering the new path, and that every directory in the chain has `__init__.py`.
- **Absorbing a moving ref (`main`) instead of a tag silently disables the build's version assertions.** A pin of `{ref: "main", version: "<base>+main.<sha>", commit: <40-hex>}` still satisfies `ref == ARG HERMES_REF` and the 40-hex check, but `expected_sqlite` (keyed by tag) and the `v\d+\.\d+`-shaped base-version assert both skip — so the SQLite/CPython expectation goes unvalidated with no warning. Record the CPython→SQLite expectation by hand when the pin is a moving ref.
- A milestone release body is mostly PR credits and contributor lists; extract headings + bold bullets first so you summarize features, not parser noise.
- The Highlights section is what upstream markets; Upgrade notes is where the wrapper breaks. Read both, act on the notes.
- Confirm each moved module path exists in the checked-out tree before writing the pin — a failed import discovered at deploy time costs a crash-loop and a redeploy, not just an edit.
- A bulk take-theirs silently RE-INTRODUCES upstream CI workflows (v1.0.1 added 5). Operator policy is `railway-validation.yml` only, and a test enforces it — after every absorb, delete all other `.github/workflows/*.yml` (`git rm -qf`; staged/added files need `-f`).
- The release-pin test must DERIVE the expected ref/commit from `railway-source.json`, not hardcode a version, or every absorb strands it. Same for `expected_sqlite` in build_hermes_image.py — add the new tag (check `pm/lock.json` CPython pin to confirm the embedded SQLite version).
- IDEMPOTENCY: before staging a release, check open PRs/branches for an existing absorb of that tag (a held milestone PR). The `main` pin lags an in-flight held absorb, so comparing only the pin would re-stage a duplicate. Skip and cite the existing PR.
- Some pre-existing test failures are environmental, not absorb-caused (e.g. `RealUpstreamHookTests` shell out to the live `/opt/hermes/repo` and need `hermes_cli` on the child path). Baseline them on a `main` worktree (`git worktree add`) before blaming the absorb; only NEW failures block.
