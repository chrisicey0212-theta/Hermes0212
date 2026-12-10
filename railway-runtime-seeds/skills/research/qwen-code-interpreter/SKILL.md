---
name: qwen-code-interpreter
description: Use when a math/data task needs server-side Python.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [qwen, code-interpreter, compute, data-analysis]
    related_skills: [hermes-model-routing]
---

# Qwen compute-only route (Responses API + code_interpreter)

A standalone helper for self-contained math / data-analysis tasks that benefits from server-side Python execution. It does NOT touch the main Hermes agent or its config — the agent keeps its function-calling tools.

## When to use
- Exact arithmetic, statistics, data transforms, charting math, algorithm checks — anything computable from data you can paste into the prompt.
- NOT for repo/live-data/code work: the sandbox is Alibaba server-side Python and CANNOT read /data/work, run local pytest, access live production surfaces, or write local files. Those need the Hermes harness.

## How to run
`python3 <this-skill>/scripts/qwen_compute.py "<task with any data inline>"`
- `--model` (default qwen4-max), `--web` (adds web_search+web_extractor; web_search bills ~$0.01/search), `--json` (raw response), `--max-tokens` (default 16000, sent as max_output_tokens).
- Long prompts with inlined CSV data: write the task to a file and pass `"$(cat task.txt)"`; redirect stdout to a file (the transcript echoes all code plus the data, ~50KB) and read back only the `ANSWER` section.
- Key read at runtime from CUSTOM_PROVIDER_API_KEY in /data/.hermes/.env; never hardcoded or printed.
- Prints ANSWER + CODE EXECUTED (with sandbox logs) + USAGE.

## Why a separate route (do not enable on the main agent)
- Built-in code_interpreter is MUTUALLY EXCLUSIVE with function calling (official doc, all methods); enabling both errors. Hermes runs on function tools, so global activation would disable terminal/execute_code/file edits/delegation and break the agent.
- Two enabling mechanisms (official doc): **Responses API** `tools=[{"type":"code_interpreter"}]` (this helper; non-streaming; returns code_interpreter_call details; qwen4-max supported). **Chat Completions** `extra_body={"enable_code_interpreter":true,"enable_thinking":true}` + `stream=true` (thinking+streaming only; NO code details returned; doc scope = Qwen3-Max series / Qwen3.5-Plus, qwen4-max not explicitly listed). The tools-based form 400s on chat_completions — wrong mechanism, not unsupported.
- Other code-related options (doc): Qwen-Coder models (qwen3-coder-plus strongest, qwen3-coder-flash cheaper) use FUNCTION CALLING + repository-level understanding + partial-mode prefix completion; doc recommends the latest general-purpose model over Qwen-Coder. Qwen Code is a separate CLI coding agent (qwenlm.github.io/qwen-code-docs).

## Billing
- code_interpreter tool: free for a limited time (official doc), no separate per-call fee — but it increases token consumption; extra reasoning/code tokens bill as Credits on Token Plan. Free window can end.
- web_search (only with --web): real fee ~$0.01/completed search, NOT covered by free quota.

## Verify
Run a computable prompt and cross-check the numeric answer locally (e.g. python3 statistics). The helper prints `ANSWER` + `CODE EXECUTED` + `USAGE`: confirm the `CODE EXECUTED` block contains the actual pandas/numpy code that produced the numbers — that is the proof the sandbox ran. Do not grep for a `code_interpreter_call` string; it is not present in the text output even when the tool did execute. On multi-part analyses, check the answer covers every numbered request — a mid-run crash still returns partial findings, so a missing section means rerun, not accept.
