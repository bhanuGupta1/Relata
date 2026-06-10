"""Signal Capture -> Conversation-to-Action -> Memory Inbox (spec section 5)."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.provider import get_provider
from ..ai.safety import redact_pii, screen_injection
from ..db import get_db
from ..models import Conversation, InboxItem, Member
from ..services import audit
from ..services.entity_resolution import resolve

router = APIRouter(prefix="/api/capture", tags=["capture"])


class CaptureIn(BaseModel):
    text: str
    event_id: int | None = None
    source_type: str = "paste"  # voice|quick_tap|paste


@router.post("")
def capture(body: CaptureIn, db: Session = Depends(get_db)):
    hits = screen_injection(body.text)
    if hits:
        audit.log(db, "injection_blocked", payload={"patterns": hits})
        db.commit()
        raise HTTPException(400, detail={"error": "Input failed injection screening", "patterns": hits})

    clean_text, pii = redact_pii(body.text)
    provider = get_provider()
    extraction = provider.extract(clean_text)
    audit.log(db, "ai_extraction", payload={"provider": provider.name, "pii_redacted": pii,
                                            "people_found": len(extraction.get("people", []))})

    convo = Conversation(event_id=body.event_id, source_type=body.source_type,
                         raw_text=clean_text, summary=extraction.get("summary", ""))
    db.add(convo)
    db.flush()

    members = db.query(Member).all()
    items = []
    for person in extraction.get("people", []):
        match = resolve(person.get("name", ""), person.get("company", ""), members)
        items.append(InboxItem(conversation_id=convo.id, kind="member_update",
                               payload={"person": person, "match": match}))
    for fu in extraction.get("follow_ups", []):
        items.append(InboxItem(conversation_id=convo.id, kind="follow_up", payload={"action": fu}))
    db.add_all(items)
    db.commit()

    return {"conversation_id": convo.id, "summary": convo.summary, "provider": provider.name,
            "pii_redacted": pii,
            "inbox_items": [{"id": i.id, "kind": i.kind, "payload": i.payload, "status": i.status} for i in items]}
