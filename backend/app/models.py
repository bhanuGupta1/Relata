"""Core entities (subset of spec section 13, Postgres-ready).

Tenant/User/auth are deliberately deferred to the full build (CLAUDE.md
roadmap); every table already carries the shape needed to add tenant_id.
"""
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    date: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Member(Base):
    __tablename__ = "members"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    company: Mapped[str] = mapped_column(String(200), default="")
    title: Mapped[str] = mapped_column(String(200), default="")
    topics: Mapped[list] = mapped_column(JSON, default=list)   # what they talk about
    needs: Mapped[list] = mapped_column(JSON, default=list)
    offers: Mapped[list] = mapped_column(JSON, default=list)   # what they can help with
    engagement_state: Mapped[str] = mapped_column(String(40), default="active")  # active|fading|at_risk
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Conversation(Base):
    """One captured signal: voice-note transcript, quick-tap, or pasted text."""
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int | None] = mapped_column(ForeignKey("events.id"), nullable=True)
    source_type: Mapped[str] = mapped_column(String(40), default="paste")  # voice|quick_tap|paste
    raw_text: Mapped[str] = mapped_column(Text)
    summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class InboxItem(Base):
    """Memory Inbox: nothing reaches the graph without human approval."""
    __tablename__ = "inbox_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"))
    kind: Mapped[str] = mapped_column(String(40))  # member_update|follow_up
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending|approved|dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Edge(Base):
    """Graph relationship with provenance: click any edge, see why it exists."""
    __tablename__ = "edges"
    id: Mapped[int] = mapped_column(primary_key=True)
    member_a: Mapped[int] = mapped_column(ForeignKey("members.id"), index=True)
    member_b: Mapped[int] = mapped_column(ForeignKey("members.id"), index=True)
    weight: Mapped[float] = mapped_column(Float, default=1.0)
    kind: Mapped[str] = mapped_column(String(40), default="co_mention")  # co_mention|co_attendance|interaction
    provenance: Mapped[list] = mapped_column(JSON, default=list)  # [{conversation_id, reason}]
    last_interaction: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Suggestion(Base):
    """Evidence-backed intro card. Confidence is computed, never model-invented."""
    __tablename__ = "suggestions"
    id: Mapped[int] = mapped_column(primary_key=True)
    member_a: Mapped[int] = mapped_column(ForeignKey("members.id"))
    member_b: Mapped[int] = mapped_column(ForeignKey("members.id"))
    reason: Mapped[str] = mapped_column(Text)
    confidence_band: Mapped[str] = mapped_column(String(10))  # High|Medium|Low
    confidence_inputs: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence: Mapped[list] = mapped_column(JSON, default=list)  # [{conversation_id, excerpt}]
    status: Mapped[str] = mapped_column(String(20), default="pending")
    draft_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AuditEvent(Base):
    """Append-only log of every AI call and state-changing action."""
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(100), default="operator")
    action: Mapped[str] = mapped_column(String(100))
    target: Mapped[str] = mapped_column(String(200), default="")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
