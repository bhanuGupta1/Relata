"use client";
/** Smart Introduction Engine + Human Approval Queue (spec sections 6-7). */
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Explain from "../explain";

const BAND_COLOR: Record<string, string> = { High: "#34d399", Medium: "#fbbf24", Low: "#f87171" };

export default function SuggestionsPage() {
  const [cards, setCards] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const load = () => api("/api/suggestions").then(setCards).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, []);

  async function generate() {
    setBusy(true);
    try { await api("/api/suggestions/generate", { method: "POST" }); await load(); }
    catch (e: any) { setError(String(e.message || e)); }
    setBusy(false);
  }

  async function act(id: number, action: "approve" | "dismiss") {
    await api(`/api/suggestions/${id}/${action}`, { method: "POST" });
    load();
  }

  const pending = cards.filter((c) => c.status === "pending");
  const decided = cards.filter((c) => c.status !== "pending");

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Introduction Queue</h1>
          <p className="sub" style={{ marginBottom: 0 }}>Where relationship intelligence becomes a result.</p>
        </div>
        <button onClick={generate} disabled={busy}>{busy ? "Scanning the graph…" : "✦ Generate suggestions"}</button>
      </div>
      <Explain title="How do these suggestions work, and why can I trust them?">
        <p><b>What it does:</b> Relata scans the graph for two people who should meet and haven't — shared topics, or one's <b>need</b> matching the other's <b>offer</b>. Each suggestion is an <b>evidence card</b>: the reason in plain language, the actual source notes, and a confidence band.</p>
        <p><b>The confidence is computed, not invented.</b> It's a composite of real signals — how many independent notes corroborate it, topic overlap, how recent the evidence is, whether they already know each other — and every input is shown on the card. A model saying "87%" is theater; this you can audit.</p>
        <p><b>The human gate:</b> approve a card and Relata drafts a warm intro <b>in your voice, for you to send yourself</b> — it never emails anyone. Low-confidence cards never even get a pre-draft. <b>Why it's useful:</b> one introduction that lands — a member meeting the right mentor, investor, or customer — is the moment a community visibly pays for itself.</p>
      </Explain>
      {error && <p className="warn">{error}</p>}
      {pending.length === 0 && (
        <div className="empty"><b>No pending suggestions.</b><br />Hit <b>Generate suggestions</b> to scan the graph for high-value introductions backed by evidence.</div>
      )}
      {pending.map((c) => <Card key={c.id} c={c} act={act} />)}
      {decided.length > 0 && <h1 style={{ fontSize: 17, marginTop: 28 }}>Decided</h1>}
      {decided.map((c) => <Card key={c.id} c={c} />)}
    </>
  );
}

function Card({ c, act }: { c: any; act?: (id: number, a: "approve" | "dismiss") => void }) {
  const [open, setOpen] = useState(false);
  const ci = c.confidence_inputs || {};
  const pct = Math.round(Math.min(1, ci.composite ?? 0) * 100);
  return (
    <div className="card hover">
      <p style={{ marginTop: 0, fontSize: 15.5 }}>
        <b>{c.member_a.name}</b> <span style={{ color: "var(--accent)" }}>↔</span> <b>{c.member_b.name}</b>{" "}
        <span className={`badge ${c.confidence_band}`}>{c.confidence_band} confidence</span>{" "}
        {c.status !== "pending" && <span className="badge kind">{c.status}</span>}
      </p>
      <p className="kv">{c.reason}</p>
      <div className="meter"><div style={{ width: `${pct}%`, background: BAND_COLOR[c.confidence_band] }} /></div>
      <p className="kv" style={{ fontSize: 12.5 }}>
        composite {ci.composite} — {ci.corroboration} corroborating note{ci.corroboration === 1 ? "" : "s"} ·
        topic overlap {ci.topic_overlap} · freshness {ci.freshness} · existing tie {ci.existing_tie}
      </p>
      {c.low_confidence_warning && <p className="warn">⚠ Weak signal — review the evidence carefully. No draft is pre-generated for Low confidence.</p>}
      <a className="kv" style={{ color: "var(--accent2)", cursor: "pointer" }} onClick={() => setOpen(!open)}>
        {open ? "▾ Hide" : "▸ Show"} the evidence ({(c.evidence || []).length} source note{(c.evidence || []).length === 1 ? "" : "s"})
      </a>
      {open && (c.evidence || []).map((e: any, i: number) => (
        <div className="evidence" key={i}>
          <b>note #{e.conversation_id}</b> ({e.date?.slice(0, 10)}) — “{e.excerpt}…” <i>matched: {(e.matched || []).join(", ")}</i>
        </div>
      ))}
      {c.draft_message && (
        <div className="draft"><b style={{ color: "var(--accent)" }}>✉ Draft intro — you send it as yourself:</b>{"\n"}{c.draft_message}</div>
      )}
      {c.status === "pending" && act && (
        <div style={{ display: "flex", gap: 8, marginTop: 13 }}>
          <button onClick={() => act(c.id, "approve")}>Approve & draft intro</button>
          <button className="ghost" onClick={() => act(c.id, "dismiss")}>Dismiss</button>
        </div>
      )}
    </div>
  );
}
