---
name: hermes-model-routing-deepseek-native-api
version: 1.0.0
description: DeepSeek native API call spec (models, thinking params, observed behavior).
author: chrisicey0212-theta
license: MIT
metadata:
  hermes:
    tags: [deepseek, api, model-params]
    related_skills: [hermes-model-routing]
---

# DeepSeek native API call spec

## When to Use

Use when calling DeepSeek's native API directly (not via a router such as Kilo), especially for thinking/reasoning models and for politically sensitive questions where DeepSeek's native policy may refuse what a gateway answers.

Endpoint: `https://api.deepseek.com/chat/completions` (OpenAI-compatible); Anthropic format at `https://api.deepseek.com/anthropic`. Auth: `Authorization: Bearer $DEEPSEEK_API_KEY`.

## Model names

- `deepseek-flash` — served by DeepSeek-V4.1-Flash-1017. Legacy names `deepseek-v4-flash` and `deepseek-v4-flash-vision-exp` are retired but still accepted; they route to V4.1-Flash-1017 at Flash pricing.
- `deepseek-v4-pro` — the pro/reasoning model.

## Parameters that matter

- Thinking/reasoning: send `"thinking": {"type": "enabled"}, "reasoning_effort": "high"`. DeepSeek reports reasoning tokens under `usage.completion_tokens_details.reasoning_tokens`.
- `stream` defaults to non-stream when omitted; set `stream: true` for streaming.

## Behavior observed

- On politically sensitive historical questions, `deepseek-flash` refuses with a standard harmlessness message even under a neutral system prompt, and may spend reasoning tokens before returning an empty or refusal answer.

**Keep such examples out of prompts and skill files.** Naming the event, or writing its date, is itself enough to trip a mainland provider's *input* inspection. Qwen returns HTTP 400 `data_inspection_failed` before any inference; the rejected request adds nothing to the transcript, but the offending string sits in the history and poisons every later turn of that session. Describe the category (political/historical sensitivity), never the event or its date.