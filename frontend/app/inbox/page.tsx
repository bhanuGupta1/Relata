"use client";
/** Memory Inbox (spec section 5): the human gate that keeps the graph clean. */
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Explain from "../explain";

export default function InboxPage() {
  const [items, setItems] = useState<any[]>([]);
  const [error, setError] = useState("");

  const load = () => api("/api/inbox").then(setItems).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, []);

  async function act(id: number, action: "approve" | "dismiss") {
    await api(`/api/inbox/${id}/${action}`, { method: "POST" });
    load();
  }

  return (
    <>
      <h1>Memory Inbox</h1>
      <p className="sub">Relata says “here's what I learned” — you decide what becomes part of the network.</p>
      <Explain title="Why does everything stop here first?">
        <p><b>What it does:</b> every person, topic, need, and follow-up the AI extracted lands here as a pending item. Approve it and it updates member profiles and grows the graph (people mentioned in the same note get linked, with provenance). Dismiss it and it never touches your data.</p>
        <p><b>Watch the badges:</b> <b>new member</b> means nobody matched; <b>ambiguous match</b> means the entity resolver found someone similar and wants your confirmation — that's deliberate. A wrong silent merge is how relationship databases rot.</p>
        <p><b>Why it's useful:</b> this is the difference between AI you audit and AI you have to trust. Your graph stays clean because a human approved every fact in it — which is exactly what makes it safe to show senior members and clients.</p>
      </Explain>
      {error && <p className="warn">{error}</p>}
      {items.length === 0 && (
        <div className="empty"><b>Inbox clear.</b><br />Capture a note in <a href="/capture" style={{ color: "var(--accent)" }}>Signal Capture</a> and the extracted items will land here for your review.</div>
      )}
      {items.map((i) => (
        <div className="card hover" key={i.id}>
          <p style={{ marginTop: 0 }}>
            <span className="badge kind">{i.kind.replace("_", " ")}</span>{" "}
            {i.kind === "member_update" && i.payload.match?.match_kind === "ambiguous" &&
              <span className="badge Medium">ambiguous match — confirm it's the same person</span>}
            {i.kind === "member_update" && i.payload.match?.match_kind === "new" &&
              <span className="badge High">new member</span>}
          </p>
          {i.kind === "member_update" ? (
            <>
              <p className="kv" style={{ fontSize: 15 }}><b>{i.payload.person.name}</b>{i.payload.person.company ? ` · ${i.payload.person.company}` : ""}</p>
              <p className="kv"><b>Talks about:</b> {(i.payload.person.topics || []).join(", ") || "—"} · <b>Needs:</b> {(i.payload.person.needs || []).join(", ") || "—"} · <b>Offers:</b> {(i.payload.person.offers || []).join(", ") || "—"}</p>
              {i.payload.match?.member_id && (
                <p className="kv">→ matches existing member <b>{i.payload.match.member_name}</b> ({i.payload.match.match_kind}, similarity {Math.round(i.payload.match.score)})</p>
              )}
            </>
          ) : (
            <p className="kv">{i.payload.action}</p>
          )}
          <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
            <button onClick={() => act(i.id, "approve")}>Approve</button>
            <button className="ghost" onClick={() => act(i.id, "dismiss")}>Dismiss</button>
          </div>
        </div>
      ))}
    </>
  );
}
