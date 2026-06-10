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
