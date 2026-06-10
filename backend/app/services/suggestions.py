"""Smart Introduction Engine + calibrated confidence (spec sections 6, 7).

Confidence is a composite of real signals — corroboration, topic overlap,
freshness, existing-tie context — mapped to High/Medium/Low with all
inputs stored on the card. Never a model-invented number.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from ..config import settings
from ..models import Conversation, Edge, Member, Suggestion

BANDS = {"High": 3, "Medium": 2, "Low": 1}


def _topic_overlap(a: Member, b: Member) -> tuple[float, list[str]]:
    ta, tb = set(map(str.lower, a.topics or [])), set(map(str.lower, b.topics or []))
    shared = sorted(ta & tb)
    denom = len(ta | tb) or 1
    return len(shared) / denom, shared


def _need_offer(a: Member, b: Member) -> list[str]:
    matches = []
    for need in (a.needs or []):
        for offer in (b.offers or []):
            if need.lower() == offer.lower() or need.lower() in offer.lower() or offer.lower() in need.lower():
                matches.append(f"{a.name} needs '{need}', {b.name} offers '{offer}'")
    return matches


def _evidence_for(db: Session, a: Member, b: Member, shared: list[str]) -> list[dict]:
    """Conversations that mention either person by name or a shared topic."""
    ev, terms = [], {a.name.split()[0].lower(), b.name.split()[0].lower(), *shared}
    for c in db.query(Conversation).order_by(Conversation.created_at.desc()).limit(200):
        low = c.raw_text.lower()
        hit = [t for t in terms if t in low]
        if hit:
            ev.append({"conversation_id": c.id, "matched": hit,
                       "excerpt": c.raw_text[:160], "date": c.created_at.isoformat()})
        if len(ev) >= 4:
            break
    return ev


def score_pair(db: Session, a: Member, b: Member, existing: Edge | None) -> dict | None:
    overlap, shared = _topic_overlap(a, b)
    needoffer = _need_offer(a, b) + _need_offer(b, a)
    if overlap == 0 and not needoffer:
        return None

    evidence = _evidence_for(db, a, b, shared)
    corroboration = len(evidence)
    now = datetime.now(timezone.utc)
    freshness = 0.0
