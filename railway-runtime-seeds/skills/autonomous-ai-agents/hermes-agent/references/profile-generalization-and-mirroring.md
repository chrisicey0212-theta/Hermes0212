# Profile generalization & cross-profile mirroring

Hermes runs multiple profiles, each a full isolated instance under `$HERMES_HOME/profiles/<name>/` with its own `skills/`, `SOUL.md`, and `memories/` (the active profile resolves to `$HERMES_HOME` itself). Two related jobs: turn a domain-specialized profile into a general one, and keep a sibling profile consistent after you change the active one.

## A profile's routing lives in THREE stores — sweep all of them

1. `skills/**/SKILL.md` + `references/**` — skill bodies and their cross-references (`related_skills:`, "see `X`").
2. `SOUL.md` — the capability-routing bullets and the request-routing rule.
3. `memories/MEMORY.md` + `memories/USER.md` — the topic→skill routing index.

Removing or renaming a domain skill and re-pointing only the skills tree leaves `SOUL.md` and `memories/*.md` citing the deleted skill name — dangling routing a future session tries to load and fails. Grep and fix all three stores, not just the one you edited first.

## skill_manage edits ONLY the active profile

`skill_manage` / `skill_view` act on the active profile's `skills/` directory. A **sibling** profile is not reachable through them — edit its files directly (`cp`, `write_file`, `patch`) under `$HERMES_HOME/profiles/<name>/...`. There is no profile argument on `skill_manage`; do not expect it to reach a sibling.

## Gate: do not touch a sibling profile without explicit direction

The active profile is yours to fix. A sibling profile backs a different session — do not edit its skills/SOUL/memories until the user explicitly says to ("mirror it", "make them the same", or names the profile). Generalize the active profile, then ASK; silently rewriting the sibling is a scope violation even when the fix is obviously right.

## Mirror active → sibling: diff before you copy

`diff <active>/<file> <sibling>/<file>` for each affected file first. If the active version is a strict superset (active = sibling + your edits + extra general sections the sibling never got), `cp` is the exact mirror and loses nothing. If the sibling has lines the active lacks (local customizations), a blind `cp` clobbers them — `patch` surgically instead. Decide per file, not per profile.

## cp does not delete — prune stale files explicitly

`cp` / `cp -r src/. dst/` overwrite and add but never remove files that exist only in the destination. After copying a generalized skill dir, `rm` any reference file the source no longer has (e.g. a domain-specific `references/<x>-two-method-cross-check.md`), or it lingers as dangling content. Destination-only files surviving a `cp -r` is exactly why pruning is a separate step, not something `cp` does for you.

## Verification sweep after generalizing

1. Grep the profile for the dropped domain's tokens, excluding metadata stores: `grep -rnE '<tok1>|<tok2>|...' SOUL.md memories skills | grep -vE '\.curator_ledger|\.usage\.json'`.
2. Separately grep for dangling references to the removed skill names (`grep -rnE '<old-skill-1>|<old-skill-2>' ...`).
3. `find . -type d \( -name '<domain>-*' -o -name '<other>-*' \)` to confirm no domain skill dirs remain.
4. Expect and KEEP a few legitimate hits: biographical identity ("does X in domain Y"), real verified test records with fetched values, real infra/project display names. These are facts, not procedure leaks — do not scrub to zero; name them as keeps and say why each stays.
5. Confirm the new general skills exist and routing cross-refs (`related_skills:`, "see `X`") point at them, not the deleted names.

## New general skills: wire all four routing surfaces

When splitting a domain skill into general ones, write them class-level (procedure + pitfalls, no domain specifics). Then add each to ALL four routing surfaces or it stays undiscoverable: the `SOUL.md` capability bullets, the `SOUL.md` request-routing rule, the `related_skills:` of sibling skills, and the `memories/` topic index.

## Mirroring a SOUL change into the repo runtime seed (durability)

Editing the live `$HERMES_HOME/SOUL.md` changes the running persona immediately, but a redeploy/boot seed-sync can re-apply the repo copy and drop the edit. This deployment keeps three SOUL copies — put a persona rule in the two that carry customizations, never the generic one:

- `$HERMES_HOME/SOUL.md` — live, operative (deployment-customized). Patch here for immediate effect; it is what the running session uses.
- `<home-repo>/railway-runtime-seeds/SOUL.md` — the runtime seed applied at build/boot; it mirrors the live customizations. Patch the SAME section here on a branch and ship via PR so it survives redeploys.
- `<home-repo>/SOUL.md` and `<home-repo>/docker/SOUL.md` — generic upstream default (short, no deployment routing). Leave untouched; never paste customizations here.

Verify the remote `main` actually carries the section before calling it durable, then fast-forward local `main`. Mirror the exact section, and keep the live file's current deployment facts (e.g. the home-repo name) rather than reverting them to the seed's older wording — the live and seed drift, and a blind copy either way reverts one.
