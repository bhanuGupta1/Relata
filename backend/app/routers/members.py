from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AuditEvent, Member

router = APIRouter(prefix="/api", tags=["members"])


@router.get("/members")
def list_members(db: Session = Depends(get_db)):
    return [{"id": m.id, "name": m.name, "company": m.company, "title": m.title,
             "topics": m.topics, "needs": m.needs, "offers": m.offers,
             "engagement_state": m.engagement_state} for m in db.query(Member).order_by(Member.name)]


@router.get("/members/{mid}")
def get_member(mid: int, db: Session = Depends(get_db)):
    m = db.get(Member, mid)
    if not m:
        raise HTTPException(404)
    return {"id": m.id, "name": m.name, "company": m.company, "title": m.title,
            "topics": m.topics, "needs": m.needs, "offers": m.offers,
            "engagement_state": m.engagement_state, "last_seen_at": m.last_seen_at.isoformat()}


@router.get("/audit")
def audit_log(limit: int = 50, db: Session = Depends(get_db)):
    q = db.query(AuditEvent).order_by(AuditEvent.ts.desc()).limit(limit)
    return [{"id": e.id, "actor": e.actor, "action": e.action, "target": e.target,
             "payload": e.payload, "ts": e.ts.isoformat()} for e in q]
