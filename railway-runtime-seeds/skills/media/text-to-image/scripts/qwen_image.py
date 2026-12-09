#!/usr/bin/env python3
"""Qwen Token Plan text-to-image helper. Generates an image and downloads it locally.
Key read at runtime from CUSTOM_PROVIDER_API_KEY in /data/.hermes/.env; never printed.
Usage: python3 qwen_image.py "<prompt>" [--model qwen-image-3.0-pro] [--size 1024*1024] [--out path]
"""
import argparse, json, os, sys, time, urllib.request, urllib.error

ENV="/data/.hermes/.env"
ENDPOINT="https://token-plan.maas.qwencloudapi.com/api/v1/services/aigc/multimodal-generation/generation"
SCRATCH="/data/.hermes/cache/scratch"

def load_key():
    if os.environ.get("CUSTOM_PROVIDER_API_KEY"):
        return os.environ["CUSTOM_PROVIDER_API_KEY"]
    with open(ENV,encoding="utf-8") as f:
        for line in f:
            line=line.strip()
            if line.startswith("CUSTOM_PROVIDER_API_KEY="):
                return line.split("=",1)[1].strip().strip('"').strip("'")
    sys.exit("CUSTOM_PROVIDER_API_KEY not found")

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("--model",default="qwen-image-3.0-pro")
    ap.add_argument("--size",default="1024*1024")
    ap.add_argument("--out",default=None)
    a=ap.parse_args()
    body={"model":a.model,"input":{"messages":[{"role":"user","content":[{"text":a.prompt}]}]},"parameters":{"size":a.size}}
    req=urllib.request.Request(ENDPOINT,data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer "+load_key(),"Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=180) as r:
            d=json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code}: {e.read().decode()[:400]}")
    try:
        url=d["output"]["choices"][0]["message"]["content"][0]["image"]
    except (KeyError,IndexError,TypeError):
        sys.exit("No image URL in response: "+json.dumps(d)[:400])
    out=a.out or os.path.join(SCRATCH,f"generated_{time.strftime('%Y%m%d_%H%M%S')}.png")
    os.makedirs(os.path.dirname(out),exist_ok=True)
    urllib.request.urlretrieve(url,out)
    print(out)

if __name__=="__main__":
    main()
