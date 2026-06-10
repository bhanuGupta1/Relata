"""Graph analytics over the relational edge table (spec sections 4, 10, 11).

LLM does extraction; people-to-people edges are derived with rules +
NetworkX, exactly per the spec's 'honest steer'.
"""
from datetime import datetime, timezone

import networkx as nx
from sqlalchemy.orm import Session

from ..models import Edge, Member


def build_nx(db: Session) -> nx.Graph:
    g = nx.Graph()
    for m in db.query(Member).all():
        g.add_node(m.id, name=m.name)
    for e in db.query(Edge).all():
        if g.has_edge(e.member_a, e.member_b):
            g[e.member_a][e.member_b]["weight"] += e.weight
        else:
            g.add_edge(e.member_a, e.member_b, weight=e.weight)
    return g


def graph_payload(db: Session) -> dict:
    g = build_nx(db)
    centrality = nx.degree_centrality(g) if g.number_of_nodes() else {}
    communities = []
    if g.number_of_edges():
        communities = list(nx.community.greedy_modularity_communities(g, weight="weight"))
    community_of = {n: i for i, c in enumerate(communities) for n in c}
    isolated = [n for n in g.nodes if g.degree(n) == 0]

    members = {m.id: m for m in db.query(Member).all()}
    now = datetime.now(timezone.utc)
    nodes = []
    for mid, m in members.items():
        days_quiet = (now - m.last_seen_at.replace(tzinfo=timezone.utc)).days
        at_risk = m.engagement_state in ("fading", "at_risk") or days_quiet > 45
        nodes.append({
            "id": mid, "name": m.name, "company": m.company, "title": m.title,
            "topics": m.topics, "needs": m.needs, "offers": m.offers,
            "centrality": round(centrality.get(mid, 0.0), 3),
            "community": community_of.get(mid, -1),
            "isolated": mid in isolated,
            "at_risk": at_risk,
        })

    edges = [{
        "id": e.id, "source": e.member_a, "target": e.member_b,
        "weight": e.weight, "kind": e.kind, "provenance": e.provenance,
        "last_interaction": e.last_interaction.isoformat(),
    } for e in db.query(Edge).all()]

    return {"nodes": nodes, "edges": edges,
            "stats": {"members": len(nodes), "edges": len(edges),
                      "communities": len(communities), "isolated": len(isolated)}}


def upsert_edge(db: Session, a: int, b: int, kind: str, conversation_id: int | None, reason: str, weight: float = 1.0):
    if a == b:
        return
    a, b = sorted((a, b))
    edge = db.query(Edge).filter(Edge.member_a == a, Edge.member_b == b, Edge.kind == kind).first()
    prov_entry = {"conversation_id": conversation_id, "reason": reason}
    if edge:
        edge.weight += weight
        edge.provenance = (edge.provenance or []) + [prov_entry]
        edge.last_interaction = datetime.now(timezone.utc)
    else:
        db.add(Edge(member_a=a, member_b=b, kind=kind, weight=weight, provenance=[prov_entry]))
