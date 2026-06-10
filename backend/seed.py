"""Seed the demo dataset (spec section 17): ~25 fictional members, 3 events,
~40 conversation notes. Entirely fictional — privacy by design.

Run: cd backend && python seed.py        (wipes and recreates relata.db data)
"""
import random
from datetime import datetime, timedelta, timezone

from app.db import Base, SessionLocal, engine
from app.models import AuditEvent, Conversation, Edge, Event, InboxItem, Member, Suggestion
from app.services.graph import upsert_edge

random.seed(42)
NOW = datetime.now(timezone.utc)

# name, company, title, topics, needs, offers, engagement_state, days_since_seen
MEMBERS = [
    ("Sarah Chen", "Kowhai Digital", "CTO", ["ai governance", "board reporting"], ["board reporting"], [], "active", 5),
    ("James Whitford", "Mero Analytics", "CEO", ["ai governance", "saas growth", "board reporting"], [], ["board reporting"], "active", 12),
    ("Ravi Patel", "Southern Stack", "VP Engineering", ["hiring", "devops"], ["hiring"], ["devops"], "active", 5),
    ("Mei Lin", "Harbour Health", "CIO", ["data privacy", "compliance"], ["compliance"], [], "active", 20),
    ("Jonah Te Rangi", "Awa Consulting", "Principal", ["ai governance", "culture"], [], ["ai governance"], "active", 5),
    ("Priya Sharma", "Fernleaf SaaS", "Head of Product", ["product strategy", "saas growth"], ["fundraising"], ["product strategy"], "active", 12),
    ("Tom Baxter", "Baxter & Co", "Founder", ["fundraising", "sales"], [], ["fundraising"], "active", 20),
    ("Aroha Ngata", "Moana Labs", "CEO", ["fundraising", "product strategy"], ["fundraising"], [], "active", 12),
    ("Dan Kowalski", "CloudPeak NZ", "Platform Lead", ["cloud costs", "devops"], [], ["cloud costs"], "active", 20),
    ("Lucy Hammond", "Brightline Legal", "Partner", ["compliance", "data privacy"], [], ["compliance"], "active", 28),
    ("Nikau Williams", "Tui Commerce", "CTO", ["security", "cloud costs"], ["security"], [], "active", 12),
    ("Grace Okafor", "Pounamu Partners", "Director", ["mentoring", "culture"], [], ["mentoring"], "active", 5),
    ("Sam Ellison", "Ellison Growth", "Advisor", ["marketing", "sales"], [], ["marketing", "sales"], "active", 28),
    ("Hana Park", "Kakapo AI", "ML Lead", ["ai governance", "security"], ["board reporting"], ["security"], "active", 12),
    ("Mike Donnelly", "Stonefield Group", "COO", ["hiring", "culture"], ["culture"], [], "active", 20),
    ("Zara Hussein", "Nimbus Health", "Founder", ["fundraising", "data privacy"], ["compliance"], [], "active", 28),
    ("Ben Carter", "Carter Robotics", "CEO", ["hiring", "product strategy"], ["hiring"], [], "active", 12),
    ("Ella Thomson", "Riverstone VC", "Partner", ["fundraising", "saas growth"], [], ["fundraising"], "active", 5),
    ("Manu Heke", "Heke Digital", "Consultant", ["marketing", "saas growth"], ["sales"], ["marketing"], "active", 20),
    ("Olivia Reed", "Reed & Associates", "Principal", ["mentoring", "board reporting"], [], ["board reporting", "mentoring"], "active", 28),
    ("Kiri Tane", "Tane Systems", "CTO", ["devops", "security"], ["devops"], [], "fading", 50),
    ("Paul Stratford", "Stratford Media", "MD", ["marketing"], ["marketing"], [], "fading", 55),
    ("Ines Garcia", "Garcia Design", "Founder", ["product strategy"], ["product strategy"], [], "at_risk", 70),
    ("Te Ao Marama Smith", "Marama Ventures", "GP", ["fundraising", "mentoring"], [], ["mentoring"], "active", 5),
    ("Noah Fletcher", "Fletcher Logistics", "CIO", ["cloud costs", "compliance"], ["cloud costs"], [], "at_risk", 75),
]

EVENTS = [("Auckland Tech Leaders — March Roundtable", 80),
          ("Founder Network — April Dinner", 50),
          ("AI Governance Workshop — May", 20)]

NOTE_TEMPLATES = [
    "{a} from {ac} talked about {t} most of the evening. {b} from {bc} joined in and they compared notes on {t2}. Worth a follow up to connect them properly.",
    "Long chat with {a} from {ac}. Big challenge right now is {need}. {b} from {bc} has solved that before, should intro them.",
    "{a} from {ac} ran a small group on {t}. {b} from {bc} asked good questions about {t2}. Follow up: send {a} the resource list.",
    "Quick corridor chat: {a} from {ac} is looking for help with {need}. Mentioned {b} from {bc} might be the right person, connect them next week.",
    "{a} from {ac} and {b} from {bc} sat together at dinner, lots of overlap on {t}. {a} also mentioned wanting an intro about {need}.",
    "Session recap: {a} from {ac} presented on {t}. {b} from {bc} offered to share their playbook on {t2}. Send follow up to both.",
]


def main():
    Base.metadata.drop_all(engine)
