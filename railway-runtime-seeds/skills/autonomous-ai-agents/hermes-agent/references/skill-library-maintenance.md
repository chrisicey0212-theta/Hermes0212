# Skill library maintenance & organisation

Maintaining the agent's own skill corpus (its procedural memory): auditing it, fixing broken skills, normalising frontmatter, reorganising. The repo already ships an authoring standard and an index builder — align to them, do not invent a parallel convention.

## The repo already has the authoring standard — read it before "organising"

- `skills/AGENTS.md` is the HARDLINE authoring standard: `description` is one sentence, ≤60 characters, ending in a period; native Hermes tool names in backticks; `platforms:` gating audited per skill (not blanket); modern section order; `scripts/`/`references/`/`templates/` only when used; a per-skill test at `tests/skills/test_<skill>_skill.py`.
- `tests/skills/test_authoring_standards.py` enforces it. Run it for anything you touch: `scripts/run_tests.sh tests/skills/`.
- `scripts/check` is the local lint suite; `scripts/run_tests.sh` is the test runner — never bare `pytest`.
- "Normalise descriptions / add an index" usually means *align to the existing ≤60 standard*, not impose a new one. Measure a description's current length before "fixing" it — many already comply, and shortening a compliant one is wasted churn.

## build_skills_index.py is NOT a local retrieval index

`scripts/build_skills_index.py` is a PUBLIC HUB catalog crawler (skills.sh / clawhub / lobehub / GitHub taps → `website/static/api/skills-index.json`). It does not index the agent's own installed skills for retrieval. The agent's own skills surface through the system-prompt skill listing and `skills_list`/`skill_view`. Do not try to "build an index" of the live corpus with this script.

## Two skill trees, both mirrored to live

- `skills/` — bundled skills (installed to the image/live at `$HERMES_HOME/skills/`).
- `railway-runtime-seeds/skills/` — operator/customised skills, re-synced to the live volume every boot.
- A skill fix must land in the repo tree (`skills/` or `railway-runtime-seeds/skills/`) via branch+PR AND be mirrored to the live copy at `/data/.hermes/skills/<category>/<name>/` so it takes effect now. Repo-only ships at the next install; live-only is lost on reseed. Edit both, and keep them byte-identical.

## Pitfall: skill script paths need the category segment

Installed skills live at `$HERMES_HOME/skills/<category>/<name>/`, so a SKILL.md that references `~/.hermes/skills/<name>/scripts/<x>.py` (missing `<category>/`) is broken — every documented command fails. Fix the path, then PROVE it: run the script with the documented path and confirm it returns real output. Do not close the fix without running it.

## Vendor skills are read-only

The `qwencloud-*` skills are a byte-identical vendored upstream package; editing them diverges from upstream sync. Treat any skill carrying an upstream author/licence block that is not ours (vendor/third-party) as locked — report the issue instead of editing it in place.

## Pitfall: rewrite stale statements — don't stack "superseded" notes

A config/doctrine skill (model routing, output-language, cost gates) that appends "this supersedes the earlier note" paragraphs instead of rewriting the stale line becomes self-contradictory: a future reader must reconstruct the timeline to know what is current, and the old value is still sitting there to be mis-read. When a standing value changes, EDIT the stale sentence to the current truth (plus, if useful, one verified-on fact) — never leave the old line with an "UPDATE:" underneath. When auditing such a skill, verify the current value against the live source (`hermes config get …`) before deciding which line is authoritative, then collapse to one current statement.

## Repo identity

Home repo is `chrisicey0212-theta/Hermes0212` (private); local clone `/data/work/Hermes-agent`, remote `newhome`. Merge authority is the operator's for this repo; other repos are review-only. Push/PR/merge via the git-token pattern in `coding-agent-discipline`. CI is billing-blocked on this account, so the merge gate is local tests + functional proof, not GitHub Actions.
