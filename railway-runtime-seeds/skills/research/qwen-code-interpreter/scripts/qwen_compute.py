#!/usr/bin/env python3
"""QwenCloud compute-only route: Responses API + built-in code_interpreter.

Standalone helper for self-contained math / data-analysis tasks. The main Hermes
agent and its config are untouched. The server-side sandbox CANNOT access local
files (/data/work), live production surfaces, or local tests.
"""
import os, sys, json, argparse, urllib.request

ENV = "/data/.hermes/.env"
BASE = "https://token-plan.maas.qwencloudapi.com/compatible-mode/v1"


def api_key():
    k = os.environ.get("CUSTOM_PROVIDER_API_KEY")
    if k:
        return k
    try:
        for line in open(ENV):
            if line.startswith("CUSTOM_PROVIDER_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    raise SystemExit("CUSTOM_PROVIDER_API_KEY not found in env or " + ENV)


def main():
    ap = argparse.ArgumentParser(description="Qwen compute-only route (code_interpreter).")
    ap.add_argument("prompt", nargs="?", help="task text; reads stdin if omitted")
    ap.add_argument("--model", default="qwen4-max")
    ap.add_argument("--web", action="store_true",
                    help="also enable web_search+web_extractor (web_search bills ~$0.01/search)")
    ap.add_argument("--max-tokens", type=int, default=16000)
    ap.add_argument("--json", action="store_true", help="print raw JSON response")
    a = ap.parse_args()
    prompt = a.prompt if a.prompt is not None else sys.stdin.read()
    if not prompt.strip():
        raise SystemExit("empty prompt")
    tools = [{"type": "code_interpreter"}]
    if a.web:
        tools += [{"type": "web_search"}, {"type": "web_extractor"}]
    payload = {"model": a.model, "input": prompt, "tools": tools,
               "max_output_tokens": a.max_tokens}
    req = urllib.request.Request(
        BASE + "/responses", data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + api_key(), "Content-Type": "application/json"})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        raise SystemExit("HTTP %s: %s" % (e.code, e.read().decode()[:600]))
    except Exception as e:
        raise SystemExit("request error: " + repr(e)[:300])
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    answer, codes = [], []
    for o in r.get("output", []):
        t = o.get("type")
        if t == "code_interpreter_call":
            if o.get("code"):
                codes.append(o["code"])
            for out in (o.get("outputs") or []):
                if out.get("logs"):
                    codes.append("[sandbox] " + str(out["logs"]))
        elif t == "message":
            for c in (o.get("content") or []):
                if isinstance(c, dict) and c.get("text"):
                    answer.append(c["text"])
    print("=== ANSWER ===")
    print("\n".join(answer) or "(no message content)")
    if codes:
        print("\n=== CODE EXECUTED ===")
        print("\n".join(codes))
    print("\n=== USAGE ===")
    print(json.dumps(r.get("usage") or {}))
    print("model:", r.get("model"))


if __name__ == "__main__":
    main()
