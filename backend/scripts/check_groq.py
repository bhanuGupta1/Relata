"""Verify the Groq key works and which models it can call.

Run locally:  cd backend && python scripts/check_groq.py
(The Cowork sandbox can't reach api.groq.com, so this runs on your machine.)
"""
import os
import sys

import httpx
from dotenv import load_dotenv

load_dotenv()
KEY = os.environ.get("GROQ_API_KEY", "")
BASE = "https://api.groq.com/openai/v1"
CANDIDATES = ["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "openai/gpt-oss-20b"]

if not KEY:
    sys.exit("GROQ_API_KEY missing — put it in backend/.env")

H = {"Authorization": f"Bearer {KEY}"}

r = httpx.get(f"{BASE}/models", headers=H, timeout=30)
r.raise_for_status()
available = sorted(m["id"] for m in r.json()["data"])
print(f"Key OK. {len(available)} models available:")
for m in available:
    print("  ", m)

print("\nLive completion test:")
for model in CANDIDATES:
    if model not in available:
        print(f"  {model}: NOT on this key")
        continue
    try:
        rr = httpx.post(f"{BASE}/chat/completions", headers=H, timeout=30, json={
            "model": model, "max_tokens": 10,
            "messages": [{"role": "user", "content": "Say OK"}]})
        rr.raise_for_status()
        remaining = rr.headers.get("x-ratelimit-remaining-requests", "?")
        print(f"  {model}: WORKS ({remaining} requests left today)")
    except httpx.HTTPStatusError as e:
        print(f"  {model}: FAILED {e.response.status_code} {e.response.text[:120]}")
