"""Entity resolution (spec section 11): rapidfuzz + same-company rule.

Ambiguous matches are never merged silently — they surface in the Memory
Inbox payload as `match` with a `match_kind` the human confirms.
Upgrade path: swap this module for dedupe/Splink when scale demands it.
"""
from rapidfuzz import fuzz

from ..models import Member

STRONG = 90
WEAK = 75


def resolve(name: str, company: str, members: list[Member]) -> dict:
    """Return {member_id, match_kind: exact|strong|ambiguous|new, score}."""
    best, best_score = None, 0.0
    for m in members:
        score = fuzz.token_sort_ratio(name.lower(), m.name.lower())
        # Same company + similar name is a strong corroborating signal.
        if company and m.company and fuzz.partial_ratio(company.lower(), m.company.lower()) > 85:
            score = min(100, score + 10)
        if score > best_score:
            best, best_score = m, score

    if best and best_score >= 100:
        return {"member_id": best.id, "member_name": best.name, "match_kind": "exact", "score": best_score}
    if best and best_score >= STRONG:
        return {"member_id": best.id, "member_name": best.name, "match_kind": "strong", "score": best_score}
    if best and best_score >= WEAK:
        return {"member_id": best.id, "member_name": best.name, "match_kind": "ambiguous", "score": best_score}
    return {"member_id": None, "member_name": None, "match_kind": "new", "score": best_score}
