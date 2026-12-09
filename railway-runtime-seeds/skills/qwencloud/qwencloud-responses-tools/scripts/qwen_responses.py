#!/usr/bin/env python3
"""QwenCloud Token Plan Responses API helper: server-side web_search / web_extractor / code_interpreter.

Verified 2026-12-07 on token-plan.maas.qwencloudapi.com with qwen4-max.
Key read at runtime from env or /data/.hermes/.env (CUSTOM_PROVIDER_API_KEY). Never prints the key.

Usage:
  python3 qwen_responses.py search "question"
  python3 qwen_responses.py fetch URL ["question"]
  python3 qwen_responses.py code "task" [--search]
Options: --model ID (default qwen4-max), --json (full structured output).
"""
import argparse
import json
import os
import sys

BASE = "https://token-plan.maas.qwencloudapi.com/compatible-mode/v1"


def load_key():
    k = os.environ.get("CUSTOM_PROVIDER_API_KEY")
    if k:
        return k
    try:
        for line in open("/data/.hermes/.env"):
            line = line.strip()
            if line.startswith("CUSTOM_PROVIDER_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    sys.exit("CUSTOM_PROVIDER_API_KEY not found in env or /data/.hermes/.env")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=["search", "fetch", "code"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--model", default="qwen4-max")
    ap.add_argument("--search", action="store_true",
                    help="code mode: also enable web_search in the same call")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    from openai import OpenAI
    client = OpenAI(api_key=load_key(), base_url=BASE, timeout=300, max_retries=1)

    if a.mode == "search":
        inp = " ".join(a.args)
        tools = [{"type": "web_search"}]
    elif a.mode == "fetch":
        url = a.args[0]
        q = " ".join(a.args[1:]) or "Summarize this page."
        inp = f"Read {url} and answer: {q}"
        tools = [{"type": "web_search"}, {"type": "web_extractor"}]
    else:
        inp = " ".join(a.args)
        tools = [{"type": "code_interpreter"}]
        if a.search:
            tools.insert(0, {"type": "web_search"})

    try:
        r = client.responses.create(model=a.model, input=inp, tools=tools, store=False)
    except Exception as e:
        msg = str(e)
        if "store" in msg and "400" in msg:
            r = client.responses.create(model=a.model, input=inp, tools=tools)
        else:
            sys.exit(f"ERROR: {msg[:500]}")

    trace = [getattr(o, "type", None) for o in r.output]
    texts = [t.text for o in r.output
             if getattr(o, "type", None) == "message"
             for t in getattr(o, "content", [])
             if getattr(t, "type", None) == "output_text"]
    usage = None
    try:
        usage = r.usage.model_dump()
    except Exception:
        pass
    result = {"status": r.status, "model": a.model, "tool_trace": trace,
              "text": "\n".join(texts), "usage": usage}
    if a.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"[{r.status}] tools: {' -> '.join(t for t in trace if t)}")
        print(result["text"] or "(no text output)")
        if usage:
            print(f"usage: in={usage.get('input_tokens')} out={usage.get('output_tokens')} total={usage.get('total_tokens')}")


if __name__ == "__main__":
    main()
