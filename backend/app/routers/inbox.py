"""Memory Inbox: the human gate between extraction and the graph."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import InboxItem, Member
from ..services import audit
from ..services.graph import upsert_edge

router = APIRouter(prefix="/api/inbox", tags=["inbox"])


@router.get("")
def list_inbox(status: str = "pending", db: Session = Depends(get_db)):
    q = db.query(InboxItem).filter(InboxItem.status == status).order_by(InboxItem.created_at.desc())
    return [{"id": i.id, "kind": i.kind, "payload": i.payload, "status": i.status,
             "conversation_id": i.conversation_id, "created_at": i.created_at.isoformat()} for i in q]


def _merge_list(old: list, new: list) -> list:
    seen = {x.lower() for x in old}
    return old + [x for x in new if x.lower() not in seen]


@router.post("/{item_id}/approve")
def approve(item_id: int, db: Session = Depends(get_db)):
    item = db.get(InboxItem, item_id)
    if not item or item.status != "pending":
        raise HTTPException(404, "No pending item with that id")

    applied = {}
    if item.kind == "member_update":
        person, match = item.payload["person"], item.payload["match"]
        if match["member_id"] and match["match_kind"] in ("exact", "strong", "ambiguous"):
            m = db.get(Member, match["member_id"])
            m.topics = _merge_list(m.topics or [], person.get("topics", []))
            m.needs = _merge_list(m.needs or [], person.get("needs", []))
            m.offers = _merge_list(m.offers or [], person.get("offers", []))
            m.last_seen_at = datetime.now(timezone.utc)
            if m.engagement_state != "active":
                m.engagement_state = "active"
                applied["re_engaged"] = True
        else:
            m = Member(name=person["name"], company=person.get("company", ""),
                       title=person.get("title", ""), topics=person.get("topics", []),
                       needs=person.get("needs", []), offers=person.get("offers", []))
            db.add(m)
            db.flush()
            applied["created"] = True
        applied["member_id"] = m.id

        # Co-mention edges: link to other members approved from the same conversation.
        siblings = db.query(InboxItem).filter(
            InboxItem.conversation_id == item.conversation_id,
            InboxItem.kind == "member_update", InboxItem.status == "approved",
            InboxItem.id != item.id).all()
        for s in siblings:
            other = s.payload.get("applied_member_id")
            if other:
                upsert_edge(db, m.id, other, "co_mention", item.conversation_id,
                            "mentioned in the same captured note")
        item.payload = {**item.payload, "applied_member_id": m.id}

    item.status = "approved"
    audit.log(db, "inbox_approved", target=f"inbox:{item.id}", payload=applied)
    db.commit()
    return {"id": item.id, "status": "approved", "applied": applied}


@router.post("/{item_id}/dismiss")
def dismiss(item_id: int, db: Session = Depends(get_db)):
    item = db.get(InboxItem, item_id)
    if not item:
        raise HTTPException(404)
    item.status = "dismissed"
    audit.log(db, "inbox_dismissed", target=f"inbox:{item.id}")
    db.commit()
    return {"id": item.id, "status": "dismissed"}
