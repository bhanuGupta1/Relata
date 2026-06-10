"""Event Impact Report (spec section 6): a summary view over data the loop
already captured — deliberately cheap, the natural close of the demo."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import AuditEvent, Conversation, Event, InboxItem, Member, Suggestion

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/impact")
def impact(event_id: int | None = None, db: Session = Depends(get_db)):
    convo_q = db.query(Conversation)
    if event_id:
        convo_q = convo_q.filter(Conversation.event_id == event_id)
    convos = convo_q.all()
    convo_ids = [c.id for c in convos]

    items = db.query(InboxItem).filter(InboxItem.conversation_id.in_(convo_ids)).all() if convo_ids else []
    member_updates = [i for i in items if i.kind == "member_update"]
    follow_ups = [i for i in items if i.kind == "follow_up"]

    suggestions = db.query(Suggestion).all()
    re_engaged = db.query(AuditEvent).filter(AuditEvent.action == "inbox_approved").all()
    re_engaged_count = sum(1 for e in re_engaged if (e.payload or {}).get("re_engaged"))

    topic_counts: dict[str, int] = {}
    for m in db.query(Member).all():
        for t in (m.topics or []):
            topic_counts[t] = topic_counts.get(t, 0) + 1
    top_topics = sorted(topic_counts.items(), key=lambda x: -x[1])[:10]

    event = db.get(Event, event_id) if event_id else None
    return {
        "event": {"id": event.id, "name": event.name} if event else None,
        "conversations_captured": len(convos),
        "member_updates": {"total": len(member_updates),
                           "approved": sum(1 for i in member_updates if i.status == "approved")},
        "follow_ups": {"total": len(follow_ups),
                       "approved": sum(1 for i in follow_ups if i.status == "approved")},
        "introductions": {"suggested": len(suggestions),
                          "approved": sum(1 for s in suggestions if s.status == "approved"),
                          "dismissed": sum(1 for s in suggestions if s.status == "dismissed")},
        "members_re_engaged": re_engaged_count,
        "top_topics": [{"topic": t, "members": n} for t, n in top_topics],
    }
