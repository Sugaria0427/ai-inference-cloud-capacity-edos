#!/usr/bin/env python3
"""Download Qwen2.5-0.5B-Instruct (~942 MiB) from hf-mirror into isolated experiment dir."""
import os
import subprocess
import urllib.request
from pathlib import Path

BASE = Path("/home/auranav/auranav/data/experiments/cloud-pres/models/qwen2.5-0.5b")
BASE.mkdir(parents=True, exist_ok=True)

FILES = [
    "config.json",
    "generation_config.json",
    "tokenizer_config.json",
    "vocab.json",
    "merges.txt",
    "model.safetensors",
]

for fn in FILES:
    dst = BASE / fn
    if dst.exists() and dst.stat().st_size > 100:
        print(f"[SKIP] {fn} ({dst.stat().st_size / 1048576:.2f} MiB)")
        continue
    url = f"https://hf-mirror.com/Qwen/Qwen2.5-0.5B-Instruct/resolve/main/{fn}"
    print(f"[GET]  {fn} ...")
    subprocess.run(["curl", "-fL", "--retry", "2", "--max-time", "300", url, "-o", str(dst)], check=True)
    print(f"[DONE] {fn} ({dst.stat().st_size / 1048576:.2f} MiB)")

print("\n=== config.json ===")
print((BASE / "config.json").read_text(encoding="utf-8"))
print("=== Disk Free ===")
subprocess.run(["df", "-h", "/"], check=False)
