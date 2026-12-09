# SOUL vs memory vs skills — identity architecture

Verified from Hermes docs (system-prompt slots, memory tool) + live boot code (`start.sh`, seed helpers).

## The three layers
- **SOUL.md = always-on IDENTITY / PERSONA + standing routing.** Injected wholesale at session start (system-prompt slot #1). This is *how to be*. Cannot be rewritten mid-session; edits apply next session.
- **memory = always-on declarative FACTS.** `MEMORY.md` (agent notes: environment, conventions, topic→skill pointers; ~2,200-char cap) + `USER.md` (who Chris is, preferences, style; ~1,375-char cap). Injected every turn. This is *what is true*. A routing index, NOT a procedure store. Imperative entries get re-read as orders and can override the live request → keep entries declarative.
- **skills = on-demand PROCEDURES** (*how to do*), loaded by trigger. Retrieval matrices, endpoint procedures, trading contracts, tone detail live here — never copied back into SOUL/memory.

## Priority: personality > memory > skills
Personality — honest, no sycophancy/praise, never fabricate, accuracy over speed, never guess — is the durable core identity, more important than mutable facts. It must survive every redeploy and stay ALWAYS-ON.
- Core personality lives inline in SOUL.md + USER.md (both always-on). Extended/situational voice detail lives in skills (`parallel-general-research`, `user-taste-profile`).
- Non-negotiables (honest / no-praise / no-fake) must NOT be routed to an on-demand file: if loaded only "when relevant," they may not fire. Keep them inline in the always-on core.

## "Sub-soul routed by SOUL" — the honest nuance
Hermes injects SOUL.md as a WHOLE at session start; there is NO native auto-injection of sub-soul files. A referenced sub-file is read only if the agent opens it (skill_view/read_file). Therefore:
- Modular persona = keep the non-negotiable core INLINE in SOUL.md; route EXTENDED detail to skills (on-demand). Do not move core honesty/no-praise into a routed sub-file.
- "Same for memory" is already the design: memory is a thin always-on router; procedures/detail live in skills. Sub-memory files face the same no-auto-injection limit — keep critical facts inline, route detail to skills.

## Persistence (operator-owned)
SOUL.md + memories/{MEMORY,USER}.md are operator-owned on the /data volume. PR #22 wires operator-precedence absorb (`sync_operator_seeds.py` + `.operator_seed_manifest.json`): seed-if-absent, absorb-if-pristine (disk == last-seeded digest), preserve-if-edited/legacy + `<stem>.repo-proposed<suffix>`. Seed skills get the same operator-edit guard on the copy path. Existing operator SOUL is legacy-unrecorded → stays preserve-mode; repo updates arrive as `.repo-proposed` for manual absorb, never auto-clobber. See `references/operator-precedence-seed-pattern.md`.

## Where things live
- Live volume: `/data/.hermes/SOUL.md`, `/data/.hermes/memories/{MEMORY,USER}.md`, `/data/.hermes/skills/<category>/<name>/SKILL.md`.
- Repo seed: `railway-runtime-seeds/{SOUL.md,config.yaml,scripts/,skills/}` — no `memories/` by default (live memory stays volume-only).
