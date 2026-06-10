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
    if evidence:
        days = (now - datetime.fromisoformat(evidence[0]["date"]).replace(tzinfo=timezone.utc)).days
        freshness = max(0.0, 1 - days / 90)
    tie = min(1.0, (existing.weight / 5)) if existing else 0.0  # already-strong tie lowers value of an intro

    composite = (0.35 * min(1, corroboration / 3) + 0.30 * overlap +
                 0.20 * freshness + 0.15 * (1 - tie) + (0.25 if needoffer else 0))
    band = "High" if composite >= 0.55 and corroboration >= 2 else ("Medium" if composite >= 0.35 else "Low")

    reason_bits = []
    if shared:
        reason_bits.append(f"both discussed {', '.join(shared[:3])} recently")
    reason_bits += needoffer[:1]
    reason = f"{a.name} ↔ {b.name}: " + "; ".join(reason_bits) + "."

    return {
        "reason": reason, "band": band, "evidence": evidence,
        "inputs": {"corroboration": corroboration, "topic_overlap": round(overlap, 2),
                   "shared_topics": shared, "need_offer_matches": needoffer,
                   "freshness": round(freshness, 2), "existing_tie": round(tie, 2),
                   "composite": round(composite, 2)},
    }


def generate(db: Session, limit: int = 8) -> list[Suggestion]:
    members = db.query(Member).all()
    edges = {tuple(sorted((e.member_a, e.member_b))): e for e in db.query(Edge).all()}
    pending = {tuple(sorted((s.member_a, s.member_b)))
               for s in db.query(Suggestion).filter(Suggestion.status != "dismissed")}
    scored = []
    for i, a in enumerate(members):
        for b in members[i + 1:]:
            key = tuple(sorted((a.id, b.id)))
            if key in pending:
                continue
            existing = edges.get(key)
            if existing and existing.weight >= 3:
                continue  # already well connected
            s = score_pair(db, a, b, existing)
            if s:
                scored.append((s["inputs"]["composite"], a, b, s))
    scored.sort(key=lambda x: -x[0])

    created = []
    for _, a, b, s in scored[:limit]:
        created.append(Suggestion(
            member_a=a.id, member_b=b.id, reason=s["reason"],
            confidence_band=s["band"], confidence_inputs=s["inputs"], evidence=s["evidence"],
        ))
    db.add_all(created)
    db.commit()
    return created


def allowed_to_draft(band: str) -> bool:
    return BANDS[band] >= BANDS[settings.draft_min_band]
