# Difficulty routing — how other AI systems decide when to think hard

Researched 2026-12-09 (Chris asked to learn from other models before setting the router).

## Chris's operational definitions (authoritative for this deployment)
- **Difficult** = user dissatisfaction with a prior answer, OR the same question repeated within a short window. Both are *correction/uncertainty signals*, not intrinsic task properties.
- **Complex** = expected multi-step involvement (planning, tool chains, analysis, code).
- **Daily** = news/lookup/chat → medium, never escalate.

## External systems and what they teach
1. **vLLM semantic-router MoM (Mixture-of-Models) router** — scores each turn 0–4 on task difficulty, explicitly including *correction signals* ("user says the previous answer was wrong"), need for deliberation/verification, and requests for brevity; maps score → effort band. Lesson: dissatisfaction and repeats are first-class routing features — matches Chris's definitions exactly. github.com/vllm-project/semantic-router (issue #1864).
2. **Ares (arXiv 2603.07915)** — adaptive *per-step* effort inside multi-step agents instead of one global level; easy steps low, hard steps high. Reported ~52.7% reasoning-token savings with maintained task success. Lesson: effort belongs at step granularity; a flat global level overpays on easy steps.
3. **HRBench (EMNLP 2025 Findings)** — taxonomy of reasoning-effort reducers in three families: prompt-based self-regulation, external routers (classifier picks the level), speculative escalation (start cheap, escalate on uncertainty/failure). Lesson: "start medium, escalate on signal" is a recognized, validated family — exactly Chris's policy.
4. **Adaptive reasoning / GRPO routing-token work (OpenReview s24a3PbGjO)** — models trained to emit a routing decision and allocate reasoning proportional to estimated difficulty; overthinking easy queries is measured waste, underthinking hard ones measured failure.
5. **Practitioner consensus (extended-thinking guidance)** — reserve high budgets for genuinely hard reasoning; everyday queries gain little and pay latency + output-token cost.

## Implemented policy (this deployment)
- Global `agent.reasoning_effort: medium`; both search planes on; code_interpreter code-only; auto excluded.
- Escalate to **xhigh** when: Chris shows dissatisfaction / repeats a question soon / task is visibly multi-step or high-stakes (data decisions, code review, specs).
- Mechanism: per-turn config resolution code-verified (`gateway/run_turn_runner.py` → `_resolve_session_reasoning_config` → `load_user_config_effective`, signature-cached fresh read) — `hermes config set agent.reasoning_effort xhigh` applies next turn; revert to medium at task close. `/reasoning xhigh` is the session-scoped user-side equivalent.
- Delegation alternative: `deep`/code routes already pin `reasoning_effort: high` (deepseek-v4-pro) — route hard reasoning there when delegation fits.
- Caveat (doc-verified): qwen4-max folds `medium` into the same internal bucket as `high` (minimal/low→low, medium/high→high, xhigh/max→xhigh; same 131072 budget) — medium↔high affects neither token burn nor speed; it is an alias. Real levers: `low` reduces thinking tokens; **`xhigh`/`max` is the only genuine escalation** that buys deeper thinking. medium↔high switching on the main model is routing discipline/labeling only. Chris chose **xhigh** as the escalation lane (2026-12-09); daily config stays medium.
