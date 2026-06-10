"""Manual core-loop check against a running server (default :8001).

Voice round-trip + capture -> approve -> generate -> approve -> report.
Run after seeding:  python scripts/loop_check.py
"""
import io
import math
import struct
import sys
import wave

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8001"
c = httpx.Client(base_url=BASE, timeout=120)

print("health:", c.get("/api/health").json())

# 1a. voice round-trip: 1s 440Hz tone (no speech) — proves upload -> Whisper -> gate.
buf = io.BytesIO()
with wave.open(buf, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
    w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / 16000)))
                           for i in range(16000)))
r = c.post("/api/capture/voice", files={"audio": ("tone.wav", buf.getvalue(), "audio/wav")})
print("voice (tone, no speech):", r.status_code, r.json() if r.status_code != 200 else
      {"transcript": r.json()["transcript"][:80], "items": len(r.json()["inbox_items"])})

# 1b. text capture
note = ("Met Priya Sharma from Tukara Labs, deep into data privacy, needs help with compliance. "
        "Lucy Hammond from Brightline Legal can help with compliance. Follow up: intro Priya and Lucy.")
r = c.post("/api/capture", json={"text": note, "source_type": "paste"}); r.raise_for_status()
cap = r.json()
print("capture:", cap["provider"], len(cap["inbox_items"]), "items")

# 2. approve member updates
for item in (i for i in cap["inbox_items"] if i["kind"] == "member_update"):
    c.post(f"/api/inbox/{item['id']}/approve").raise_for_status()
print("approved member updates")

# 3-4. suggestions -> approve first card
cards = c.post("/api/suggestions/generate").json()
assert cards, "no suggestion cards"
card = cards[0]
approved = c.post(f"/api/suggestions/{card['id']}/approve").json()
print(f"suggestion: {card['confidence_band']} -> draft: {bool(approved['draft_message'])}")

# 5. report
rep = c.get("/api/reports/impact").json()
print("report:", rep["conversations_captured"], "convos,",
      rep["introductions"]["approved"], "intros approved")
print("LOOP OK")
