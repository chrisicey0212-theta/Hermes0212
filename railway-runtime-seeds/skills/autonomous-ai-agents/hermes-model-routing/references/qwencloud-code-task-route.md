# QwenCloud code-task route (verified live 2026-12-07)

Sources: docs.qwencloud.com structured-output, function-calling, thinking, cot-summary; token-plan integration-overview + decision-model; corroborated via Keenable + Parallel. Structured output verified live on our Token Plan endpoint for qwen4-max AND deepseek-v4.1-flash-1017.

## Structured output (JSON Schema, strict)
- Chat Completions: `response_format={"type":"json_schema","json_schema":{"name":...,"strict":true,"schema":{"type":"object","properties":{...},"required":[...],"additionalProperties":false}}}`. Responses API: set `text.format` (same value shape).
- JSON Object mode `{"type":"json_object"}`: valid JSON but no structure guarantee; prompt MUST contain the word "JSON" (else 400). JSON Schema mode needs no keyword.
- Strict-schema supported models: qwen4-max, qwen3.8-max/flash, qwen3.7-max/plus/flash, deepseek-v4.1-flash / -1017 / v4-pro. Others fall back to plain JSON.
- **Do NOT set max_tokens / max_completion_tokens with structured output** — caps truncate the JSON mid-string → invalid. Leave unset (model max).
- Turn thinking OFF for short exact schema answers (thinking tokens add cost + truncation risk).
- Multimodal input (image/video/audio) does NOT support json_schema → auto-falls back to json_object.
- Optional fields: omit from `required`, or use union type `["string","null"]` + keep in required (always present, maybe null).
- Unsupported strict keywords → 400: number `multipleOf`; array `uniqueItems`,`contains`,`minContains`,`maxContains`,`additionalItems`; object `patternProperties`,`propertyNames`.
- Supported: type (incl union/null), enum/const, local `$defs`+`$ref` (external refs no-op), anyOf/oneOf/allOf/not (oneOf not strictly exactly-one), if/then/else, title/description/default/examples (hints), string minLength/maxLength/pattern/format/contentMediaType/contentEncoding, number minimum/maximum/exclusive*, array items/prefixItems/minItems/maxItems/unevaluatedItems, object properties/required/additionalProperties/minProperties/maxProperties/dependentRequired/dependentSchemas/unevaluatedProperties.
- Use SDK `.parse` with Pydantic/Zod to auto-generate schema + type-safe parsed result. Validate json_object output downstream (jsonschema/Ajv) before use.

## Thinking output budget (fix for empty/truncated output)
- qwen4-max defaults: enable_thinking=true, preserve_thinking=true, reasoning_effort=high, thinking_budget=131072. temperature 1.0 thinking / 0.7 non-thinking; top_p 0.95/0.8; presence_penalty 0.0 thinking / 1.5 non-thinking.
- Thinking + final answer share an output budget up to 262144 (thinking) / 131072 (non-thinking).
- **Use `max_completion_tokens`** (limits CoT+answer, NO 32768 cap). **`max_tokens` with thinking on is capped [1,32768]** (400 outside) and limits only the final reply; deprecated. New integrations use max_completion_tokens.
- `thinking_budget` caps reasoning tokens; on reaching it the model stops thinking and answers. Chat Completions + DashScope ONLY (not Responses). Positive integer (0 rejected). Cannot combine with reasoning_effort on qwen3.8-max.
- reasoning_effort mapping (qwen4-max): minimal/low→low, medium/high→high, xhigh/max→xhigh, none disables thinking. Effort alone retains 131072 budget. Budget alone: 1–4096→low, 4097–131072→high, 131073–262144→xhigh (retains supplied budget). Responses uses reasoning.effort; Anthropic output_config.effort.
- Non-standard params (enable_thinking, thinking_budget, reasoning_effort, preserve_thinking, thinking_display) go in `extra_body` (Python SDK).
- Degenerate A/B lesson: a reasoning router (auto→Qwen3.8) spent the whole budget on thinking → finish=length, EMPTY content. Fix: cap thinking_budget and/or raise max_completion_tokens (65536+); gate on content+finish_reason, never HTTP 200.
- Long prompt + thinking → timeout/truncation: disable thinking, or stream, or client timeout ≥180s. Streaming recommended.

## preserve_thinking + thinking summary/encryption
- qwen4-max preserve_thinking=true default: in multi-turn (incl tool-call loops) return historical assistant `reasoning_content`; do NOT concat into content. Omitting degrades accuracy.
- `thinking_display="summarized"` (Chat/DashScope) → summary in reasoning_content + encrypted full thinking in `encrypted_content`. Responses: reasoning.summary="auto" → summary[].text + encrypted_content. Anthropic: thinking.display="summarized" → thinking + signature. No extra charge.
- Replay ciphertext unchanged to restore reasoning; keep standalone empty-text ciphertext frames (complete value, not a delta); don't fabricate ciphertext from a summary; retain historical images/videos separately.

## Function calling
- All general-purpose text models support it (Qwen, DeepSeek, Kimi, GLM, MiniMax) + VL/omni for vision.
- Thinking mode: tool_choice only `auto`/`none`. Force a specific tool → set enable_thinking=false first. `tool_choice="required"` NOT supported on Qwen series (non-thinking can't guarantee; thinking unsupported).
- parallel_tool_calls default true (kimi-k3 ignores false). Use parallel only for independent tasks; serial loop for dependent.
- Keep candidate tools ≤20; pre-filter large libraries (semantic/keyword/lightweight router). Least privilege: read-only default; human-confirm irreversible writes. Timeouts + fallback per step.
- Remove tool_choice when summarizing tool outputs (else still returns tool calls).
- Responses API: FLAT tool schema (type/name/description/parameters top-level, not nested under function); tool calls appear as `function_call` items in output array.
- GLM: extra_body={"tool_stream":true} required (glm-5.3 defaults true). Streaming: aggregate argument deltas by index before JSON parse.
- Tool descriptions bill as input tokens. Thinking+FC: include reasoning_content when sending tool results back.

## decision-model (cheap structured judgments)
- Endpoint: POST {base}/systemone (base = token-plan compatible-mode/v1). model="decision-model" (or decision-model-preview).
- Body: {model, state (text/object/array), questions:{<id>:{type:choice|noul|score, instructions, criteria}}, image/images optional}.
- Response: answers.<id>.{choice|noul|score, probabilities (sum 1), confidence}; score also legend; usage.input_tokens; latency_ms.
- choice=pick option; noul=P(yes) 0..1; score=probability-weighted level index. Mix types in one call; evaluated in parallel.
- No natural-language text → latency/cost independent of output length. Ideal: routing, classification, moderation, ticket triage, agent-completion verification, code-review verdicts.
- Auth: Bearer Token Plan key (sk-sp-). **Token Plan Personal Edition only.** Input ≈$0.042/1M; max input/context 262K.
- criteria carries judgment boundaries (describe borderline cases explicitly). Low confidence → human review, don't retry. Errors: 401 key, 422 body validation (names field), 429/529 backoff. Keep human review for high-risk actions.
- Images: up to 4/question, 16/request; local image → base64 data URL.

## Media integration (Token Plan, outside text protocol)
- Agent tools natively handle only text-generation protocols. Image/video/speech/realtime need Skills/Slash Commands/Agents.
- Hermes skill paths: image → ~/.hermes/skills/media/text-to-image/SKILL.md (created); moderation/decision → ~/.hermes/skills/moderation/review-comments/SKILL.md.
- Image gen: POST https://token-plan.maas.qwencloudapi.com/api/v1/services/aigc/multimodal-generation/generation; model qwen-image-3.0-pro default; image URL output.choices[0].message.content[0].image; URLs expire → download promptly; billed per output image. See text-to-image skill.
