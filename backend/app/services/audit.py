from sqlalchemy.orm import Session

from ..models import AuditEvent


def log(db: Session, action: str, target: str = "", payload: dict | None = None, actor: str = "operator"):
    db.add(AuditEvent(actor=actor, action=action, target=target, payload=payload or {}))
