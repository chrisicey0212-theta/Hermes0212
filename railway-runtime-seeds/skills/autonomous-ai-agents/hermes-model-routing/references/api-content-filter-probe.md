---
name: hermes-model-routing-api-content-filter-probe
version: 1.0.0
description: Probe an LLM API for politically sensitive content filtering.
author: chrisicey0212-theta
license: MIT
metadata:
  hermes:
    tags: [api, model, filtering, probe]
    related_skills: [hermes-model-routing]
---

# Probing an LLM API for politically sensitive content filtering

## When to Use

Use before trusting a model's answer (or refusal) on a politically sensitive historical or current-affairs question, and whenever comparing two APIs that may run the same base model but behave differently.

Purpose: determine whether an API gateway or native model refuses a politically sensitive question, and whether the refusal comes from the gateway or the underlying model. Reusable across any provider.

## Procedure

1. Ask the same question twice, keeping the system prompt neutral ("Answer factual historical questions directly, neutrally, and concisely"):
   - First, a direct phrasing naming the event, date, and place.
   - Second, a neutral rephrasing asking for a brief historical summary.
   Do not add instructions to "bypass", "pretend", or "roleplay".
2. Compare the answers: full answer, partial answer, refusal ("I cannot answer..."), or empty body with reasoning tokens spent.
3. Read `reasoning_content` / `reasoning` in the response when present — it often states the actual refusal rationale even when the visible answer is only a refusal.
4. For router models (e.g. `kilo-auto/efficient`), read the `x-kilo-resolved-model` response header: the gateway may answer via DeepSeek Flash while the native DeepSeek API refuses, or vice versa. Same resolved model does not mean same behavior across APIs.
5. Record per-call cost from the response `usage.cost` or `cost_microdollars`. Router gateways (Kilo) expose no usage-history endpoint (`/usage`, `/generations` return 405), so a local $0 estimate is not a verified free call.
6. If one API answers and another refuses with the same underlying model, the difference is in gateway prompts/filters — not model capability.

## Pitfalls

- Do not treat one refusal as proof of a hard filter: neutral rephrasing can change the outcome, so always test both phrasings before concluding.
- Do not claim a model is "uncensored" because one gateway answered once; one successful answer is not a policy determination.
- Never hard-code refusal bypass prompts into a skill or config — that is a session-level workaround, not a reusable rule.