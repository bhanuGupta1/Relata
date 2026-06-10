"""Model-provider abstraction (spec section 9: model-agnostic orchestration).

GroqProvider speaks the OpenAI-compatible API, so adding OpenAI/Anthropic
fallback later means one more subclass, no call-site changes.
MockProvider keeps the whole app runnable with zero keys (and powers tests).
"""
from __future__ import annotations

import json
import re

import httpx

from ..config import settings

EXTRACTION_SYSTEM = """You extract structured relationship intelligence from an operator's rough notes about community conversations.
Return ONLY valid JSON:
{
  "summary": "2-3 sentence recap",
  "people": [{"name": "", "company": "", "title": "", "topics": [], "needs": [], "offers": []}],
  "follow_ups": ["specific follow-up action"]
}
Rules: only include people actually mentioned. topics = subjects they discussed. needs = help they asked for. offers = things they can help others with. Never invent facts not in the note."""

DRAFT_SYSTEM = """You draft a warm, short introduction email connecting two people, written in the operator's voice (first person, friendly, no corporate fluff, no exclamation marks, under 120 words). The operator will send it themselves. Return only the message text."""


class BaseProvider:
    name = "base"

    def extract(self, text: str) -> dict:
        raise NotImplementedError

    def draft_intro(self, a: dict, b: dict, reason: str) -> str:
        raise NotImplementedError

    def transcribe(self, audio: bytes, filename: str, content_type: str) -> str:
        raise NotImplementedError


class GroqProvider(BaseProvider):
    name = "groq"

    def _chat(self, system: str, user: str, json_mode: bool = False, model: str | None = None) -> str:
        body = {
            "model": model or settings.groq_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.2,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        r = httpx.post(
            f"{settings.groq_base_url}/chat/completions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json=body,
            timeout=60,
        )
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

    def extract(self, text: str) -> dict:
        out = self._chat(EXTRACTION_SYSTEM, text, json_mode=True)
        return json.loads(out)

    def draft_intro(self, a: dict, b: dict, reason: str) -> str:
        user = (
            f"Person A: {a['name']}, {a.get('title','')} at {a.get('company','')}. Topics: {', '.join(a.get('topics', []))}.\n"
            f"Person B: {b['name']}, {b.get('title','')} at {b.get('company','')}. Topics: {', '.join(b.get('topics', []))}.\n"
            f"Why they should meet: {reason}"
        )
        return self._chat(DRAFT_SYSTEM, user, model=settings.groq_draft_model)

    def transcribe(self, audio: bytes, filename: str, content_type: str) -> str:
        r = httpx.post(
            f"{settings.groq_base_url}/audio/transcriptions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            files={"file": (filename, audio, content_type)},
            data={"model": settings.groq_stt_model, "response_format": "json", "temperature": "0"},
            timeout=120,
        )
        r.raise_for_status()
        return r.json().get("text", "").strip()


class MockProvider(BaseProvider):
    """Deterministic, key-free fallback. Heuristic extraction good enough to
    demo the loop; replaced transparently the moment GROQ_API_KEY is set."""

    name = "mock"
    _topic_words = [
        "ai governance", "hiring", "fundraising", "board reporting", "security",
        "saas growth", "devops", "culture", "mentoring", "data privacy",
        "product strategy", "cloud costs", "compliance", "marketing", "sales",
    ]

    def extract(self, text: str) -> dict:
        people = []
        # "Sarah Chen from Kowhai Digital ..." / "Sarah from Kowhai ..."
        for m in re.finditer(
            r"([A-Z][a-z]+(?: [A-Z][a-z]+)?) (?:from|at|of) ([A-Z][A-Za-z&]+(?: [A-Z][A-Za-z&]+)*)", text
        ):
            name, company = m.group(1), m.group(2)
            window = text[max(0, m.start() - 80): m.end() + 200].lower()
            topics = [t for t in self._topic_words if t in window]
            needs = topics[:1] if any(k in window for k in ("needs", "asking", "looking for", "wants")) else []
            offers = topics[:1] if any(k in window for k in ("solved", "can help", "expert", "offered")) else []
            if not any(p["name"] == name for p in people):
                people.append({"name": name, "company": company, "title": "",
                               "topics": topics, "needs": needs, "offers": offers})
        follow_ups = [s.strip() for s in re.split(r"[.\n]", text)
                      if re.search(r"\b(follow up|intro|connect|send|share)\b", s, re.I)][:5]
        summary = (text[:220] + "…") if len(text) > 220 else text
        return {"summary": summary, "people": people, "follow_ups": follow_ups}

    def draft_intro(self, a: dict, b: dict, reason: str) -> str:
        return (
            f"Hi {a['name']}, hi {b['name']} — I wanted to connect you two. "
            f"{reason} I think a conversation would be valuable for both of you. "
            f"I'll leave you to find a time."
        )

    def transcribe(self, audio: bytes, filename: str, content_type: str) -> str:
        # No key, no STT — return a canned transcript so the voice loop stays
        # demoable end-to-end (matches the seeded demo cast).
        return (
            "Quick note from the meetup. Sarah Chen from Kowhai Digital talked about ai governance "
            "all evening, she needs board reporting help. Jonah Te Rangi from Awa Consulting has "
            "solved ai governance before. Follow up: intro Sarah and Jonah next week."
        )


def get_provider() -> BaseProvider:
    return GroqProvider() if settings.groq_api_key else MockProvider()
