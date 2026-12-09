# Operator-precedence seed pattern (SOUL / memory / skills)

## When to apply

Any seed-sync that touches operator-owned files on a persistent volume where redeploy must never clobber accumulated operator state, while still allowing repo-carried updates to flow in when the operator has not diverged.

## Digest-manifest absorb-or-preserve

Per file:
1. **Target absent** → seed from repo; record the seed's digest in the manifest as the "last-seeded" digest.
2. **Target present and current bytes == last-seeded digest** → pristine. If repo seed differs, absorb: copy repo bytes over target, update manifest to new digest.
3. **Target present and current bytes != last-seeded digest** → operator-edited or legacy. Preserve target unchanged. If repo seed differs from target, write repo bytes to `<stem>.repo-proposed<suffix>` for manual review. Do not record operator bytes in the manifest.
4. **Target == repo seed (no change)** → no-op; manifest stays current.

## Manifest rules

- The manifest records **only** bytes that were seeded/absorbed by the system, never operator bytes.
- Write the manifest atomically (temp file + replace).
- Refresh `.repo-proposed` files each boot so they reflect the current repo proposal and don't accumulate stale proposals.
- Refuse symlinks on both seed source and volume target.

## Scope distinction

- **Seed skills** (repo-controlled): re-applied every boot; copy path must also respect the operator-edit guard — absorb only absent/pristine files, preserve operator edits. Retirement path already preserves operator-edited files; extend the same guard to the copy path.
- **SOUL.md / memory** (operator-owned): seed-if-absent plus operator-precedence absorb; never clobber. Memory stays volume-only unless the repo explicitly carries it.

## File layout

```
railway-runtime-seeds/
  SOUL.md
  memories/MEMORY.md   # optional; only if repo should carry memory
template_helpers/
  sync_operator_seeds.py   # digest-manifest helper for SOUL/memory
sync_runtime_seed_skills.py  # extended with operator-edit guard on copy path
start.sh
  # wires both helpers at boot
```

## Acceptance criteria

- Redeploy with operator-edited SOUL/memory on volume → files unchanged; repo version appears as `.repo-proposed`.
- Redeploy with pristine volume SOUL/memory → repo update absorbed.
- Fresh volume → seeded from repo; memory seeded only if repo carries it.
- Operator edit to a seed-managed skill survives redeploy.
