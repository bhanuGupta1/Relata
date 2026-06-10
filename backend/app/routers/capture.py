"""Signal Capture -> Conversation-to-Action -> Memory Inbox (spec section 5)."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..ai.provider import get_provider
from ..ai.safety import redact_pii, screen_injection
from ..db import get_db
from ..models import Conversation, InboxItem, Member
from ..services import audit
from ..services.entity_resolution import resolve

router = APIRouter(prefix="/api/capture", tags=["capture"])

# Groq free tier caps audio uploads at 25MB; stay under it and bound memory.
MAX_AUDIO_BYTES = 20 * 1024 * 1024
ALLOWED_AUDIO_TYPES = {
    "audio/webm", "audio/ogg", "audio/wav", "audio/x-wav", "audio/wave",
    "audio/mpeg", "audio/mp3", "audio/mp4", "audio/m4a", "audio/x-m4a", "audio/flac",
}


class CaptureIn(BaseModel):
    text: str
    event_id: int | None = None
    source_type: str = "paste"  # voice|quick_tap|paste


def ingest_text(db: Session, text: str, event_id: int | None, source_type: str) -> dict:
    """Shared pipeline: injection screen -> PII redaction -> extraction -> Memory Inbox.

    Every capture mode (paste, voice transcript) goes through here so the
    safety layer can never be bypassed. Nothing is auto-applied: items wait
    in the inbox for human approval.
    """
    hits = screen_injection(text)
    if hits:
        audit.log(db, "injection_blocked", payload={"patterns": hits})
        db.commit()
        raise HTTPException(400, detail={"error": "Input failed injection screening", "patterns": hits})

    clean_text, pii = redact_pii(text)
    provider = get_provider()
    extraction = provider.extract(clean_text)
    audit.log(db, "ai_extraction", payload={"provider": provider.name, "pii_redacted": pii,
                                            "people_found": len(extraction.get("people", []))})

    convo = Conversation(event_id=event_id, source_type=source_type,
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


@router.post("")
def capture(body: CaptureIn, db: Session = Depends(get_db)):
    return ingest_text(db, body.text, body.event_id, body.source_type)


@router.post("/voice")
async def capture_voice(audio: UploadFile = File(...), event_id: int | None = Form(None),
                        db: Session = Depends(get_db)):
    """Voice dump: browser recording -> Whisper transcript -> the same gated pipeline."""
    content_type = (audio.content_type or "").split(";")[0].strip().lower()
    if content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(415, detail=f"Unsupported audio type: {content_type or 'unknown'}")

    data = await audio.read(MAX_AUDIO_BYTES + 1)
    if len(data) > MAX_AUDIO_BYTES:
        raise HTTPException(413, detail=f"Audio too large (max {MAX_AUDIO_BYTES // (1024 * 1024)}MB)")
    if not data:
        raise HTTPException(422, detail="Empty audio upload")

    provider = get_provider()
    transcript = provider.transcribe(data, audio.filename or "recording.webm", content_type)
    audit.log(db, "ai_transcription", payload={"provider": provider.name, "bytes": len(data),
                                               "transcript_chars": len(transcript)})
    if not transcript:
        db.commit()
        raise HTTPException(422, detail="Transcription returned no speech")

    result = ingest_text(db, transcript, event_id, "voice")
    result["transcript"] = redact_pii(transcript)[0]
    return result
