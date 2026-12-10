# Token Plan model tier map (snapshot: Dec 2026)

Dated capability snapshot for Token Plan (allowlist itself: CDN `qwencloud-token-plan-models.md`).
Score scale: Artificial Analysis Intelligence Index (max/xhigh effort unless noted), 0–100, composite
of 9 evals in 4×25% categories. **Refresh with web search before quoting — numbers move monthly.**

## What the index measures

- Knowledge Work 25%: AA-Briefcase v1.1 15%, AutomationBench-AA 5%, GDP.pdf 5%.
- Coding 25%: FrontierCode-AA 2.0 15%, Terminal-Bench 4.x 10%.
- Science 25%: Terminal-Bench-Science 15%, CritPt v2 Hard Subset 10% (physics).
- General 25%: AA-Omniscience v1.1 15% (10% accuracy + 5% non-hallucination, 3,000 Qs) and
  HLE-Diamond 10% (1,000 expert Qs = Humanity's Last Exam refined).
- Primarily text + English; vision only inside some evals (HLE-Diamond images, GDP.pdf pages).

## Tier standings (Dec 2026 snapshot)

| Model | AA Index | Notes |
|---|---|---|
| qwen4-max | 43 | Top general model on plan. Strong agentic (BenchLeader ~71.6; benchlm agentic 72.8). |
| glm-5.4 | 42 | Newest plan flagship (23 Nov). Wins physics (CritPt 52 vs 43), hard repo coding (FrontierCode 28.2 vs 26.5), faster/task (14.1 vs 19.0 min). Loses knowledge (Omniscience 17 vs 28), HLE-Diamond 36.9 vs 44.9, agentic. 43 vs 42 at different effort settings = tie. |
| kimi-k2.7-code (Team only) | ~52 overall (coding ~49) | Coding/MCP specialist, NOT a general flagship: Kimi Code Bench v2 62.0, MCP Mark Verified 81.1 (beats Opus 4.8's 76.4), ~30% fewer reasoning tokens than K2.6. benchlm coding 49.2 vs Opus 5.5's 88.3. |
| deepseek-v4.1-flash-1017 | 32 (max) / 29 (high) / 19 (non-thinking) | Budget coding workhorse. 552B MoE, 16B active/token. FrontierMath T4 26.8% vs Opus 95%; 1.58 misleading claims/answer. Wins routine coding composites (bito 73.2% vs Sonnet 68.3/Haiku 66.5), near-Opus code-review recall (49 vs 51 bugs) at ~1/5 cost, ~1/20th session cost on OpenRouter. |
| glm-5.3 | 32 | Previous Zhipu flagship; thinking-only. |
| deepseek-v4-pro-0813 | 23.1 | DeepSeek's older "Pro"; weaker than Flash-1017 on both index and code review. |
| Claude (NOT on plan) | Opus 5.5 ~59, Sonnet 5.5 ~55, Haiku 5.5 36.5 | PAYG only — Anthropic absent from the allowlist. Fable 5.2 tops coding/SimpleBench boards. |

## Why a Flash model scores low (explain by mechanism)

- **Small active params**: 16B active/token vs dense flagships burning far more compute per token →
  cheap and fast, but hard science/expert reasoning needs depth per token.
- **Hallucination penalty**: AA-Omniscience's 5% non-hallucination component punishes confident
  guessing directly; verbose-but-shallow models are hit twice (10% accuracy + 5% non-hallucination).
- **Max effort adds little**: 29 (high) → 32 (max). Token volume ≠ reasoning quality — eval used
  210M tokens vs 140M median and still scored lower.
- **Coding is only 25% of the index**, and FrontierCode (hard repo work) dominates that category, not
  routine coding — a budget coder's strength is underweighted.

## Plan coverage

- Individual: 25 exact IDs; Team: 34 (superset). Team adds: qwen3.6-plus, qwen-image-2.0(-pro),
  kimi-k2.5 / k2.6 / k2.7-code, glm-5.1, glm-5, MiniMax-M2.5.
- Not on plan (PAYG only): any Claude/GPT/Gemini ID, kimi-k3, qwen3.8-omni, OCR/embedding specialists.
- Ask the user which edition (Individual/Team) before assuming Team-only models are available.

## Sources to refresh

- https://artificialanalysis.ai/methodology/intelligence-benchmarking (index composition; current
  index version in the page header)
- https://artificialanalysis.ai/models/comparisons/<model-a>-vs-<model-b>
- https://benchlm.ai/compare/<a>-vs-<b> · https://benchleader.com/leaderboards/best/coding
- https://openrouter.ai/blog/insights/deepseek-vs-claude (real session costs, adoption share)
- https://bito.ai/blog/ (agentic coding on real repos) · https://kodus.io/en/deepseek-vs-claude (code review)
