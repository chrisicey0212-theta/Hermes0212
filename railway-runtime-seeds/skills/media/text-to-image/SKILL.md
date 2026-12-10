---
name: text-to-image
description: Use when asked to generate an image from text (Token Plan).
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [image, text-to-image, qwen, token-plan, media]
    related_skills: [hermes-model-routing]
---

# Text-to-image (Qwen Token Plan)

## When to Use
Chris explicitly asks to generate/draw/create an image from a text description. Do NOT auto-generate (his standing no-images-unless-asked preference).

Use when Chris asks to generate/draw an image from a text description. Token Plan image generation is OUTSIDE the text-generation protocol (OpenAI/Anthropic-compatible) — call it through this skill's helper, never the main chat route. Canonical Hermes path per the Token Plan integration-overview doc.

## Route
- Endpoint: `POST https://token-plan.maas.qwencloudapi.com/api/v1/services/aigc/multimodal-generation/generation`
- Auth: `Authorization: Bearer <Token Plan key>` (`CUSTOM_PROVIDER_API_KEY`, `sk-sp-`). Read at runtime from `/data/.hermes/.env`; never print or hardcode.
- Models: `qwen-image-3.0-pro` (default; text-to-image + image-to-image), `wan2.7-image`, `wan2.7-image-pro`; `qwen-image-2.0-pro` / `qwen-image-2.0` are Team Edition only.
- Body: `{"model":"<model>","input":{"messages":[{"role":"user","content":[{"text":"<prompt>"}]}]},"parameters":{"size":"1024*1024"}}` (size optional; model auto-selects if omitted).
- Response image URL: `output.choices[0].message.content[0].image`. Usage: `usage.image_count/width/height`. **URLs expire — download promptly.**
- Billing: per output image (Credits); actual consumption in the console Usage page.

## How
```
python3 scripts/qwen_image.py "<prompt>" [--model qwen-image-3.0-pro] [--size 1024*1024] [--out /path.png]
```
Downloads to scratch (default `generated_<timestamp>.png`) and prints the local path. Send with `MEDIA:/path` only when Chris asked for the image.

## Rules
- **No images unless Chris asks** (standing preference). Do not auto-generate; this skill is invoked on an explicit image request.
- Key never in logs/repo/command files. Generated URLs expire — download immediately.
- Media capability, separate from the code/compute routes (`qwen-code-interpreter`) and the main agent.
