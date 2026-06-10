"""Smart Introduction Engine + Human Approval Queue (spec sections 6, 7)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..ai.provider import get_provider
from ..db import get_db
from ..models import Member, Suggestion
from ..services import audit
from ..services.suggestions import allowed_to_draft, generate

router = APIRouter(prefix="/api/suggestions", tags=["suggestions"])


def _card(s: Suggestion, db: Session) -> dict:
    a, b = db.get(Member, s.member_a), db.get(Member, s.member_b)
    return {"id": s.id, "member_a": {"id": a.id, "name": a.name, "company": a.company},
            "member_b": {"id": b.id, "name": b.name, "company": b.company},
            "reason": s.reason, "confidence_band": s.confidence_band,
            "confidence_inputs": s.confidence_inputs, "evidence": s.evidence,
            "status": s.status, "draft_message": s.draft_message,
            "low_confidence_warning": s.confidence_band == "Low"}


@router.get("")
def list_suggestions(status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Suggestion).order_by(Suggestion.created_at.desc())
    if status:
        q = q.filter(Suggestion.status == status)
    return [_card(s, db) for s in q]


@router.post("/generate")
def generate_suggestions(db: Session = Depends(get_db)):
    created = generate(db)
    audit.log(db, "suggestions_generated", payload={"count": len(created)})
    db.commit()
    return [_card(s, db) for s in created]


@router.post("/{sid}/approve")
def approve(sid: int, db: Session = Depends(get_db)):
    s = db.get(Suggestion, sid)
    if not s or s.status != "pending":
        raise HTTPException(404, "No pending suggestion with that id")
    s.status = "approved"
    # Drafting happens only AFTER human approval, and never for Low confidence.
    if allowed_to_draft(s.confidence_band):
        a, b = db.get(Member, s.member_a), db.get(Member, s.member_b)
        provider = get_provider()
        s.draft_message = provider.draft_intro(
            {"name": a.name, "company": a.company, "title": a.title, "topics": a.topics},
            {"name": b.name, "company": b.company, "title": b.title, "topics": b.topics},
            s.reason)
        audit.log(db, "ai_draft_intro", target=f"suggestion:{s.id}", payload={"provider": provider.name})
    audit.log(db, "suggestion_approved", target=f"suggestion:{s.id}")
    db.commit()
    return _card(s, db)


@router.post("/{sid}/dismiss")
def dismiss(sid: int, db: Session = Depends(get_db)):
    s = db.get(Suggestion, sid)
    if not s:
        raise HTTPException(404)
    s.status = "dismissed"
    audit.log(db, "suggestion_dismissed", target=f"suggestion:{s.id}")
    db.commit()
    return {"id": s.id, "status": "dismissed"}
