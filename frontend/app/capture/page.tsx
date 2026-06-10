"use client";
/** Signal Capture (spec section 5): effortless intake is the make-or-break. */
import { useState } from "react";
import { api } from "@/lib/api";
import Explain from "../explain";

const EXAMPLES = [
  "Sarah Chen from Kowhai Digital talked about ai governance all evening, she needs board reporting help. Jonah Te Rangi from Awa Consulting has solved ai governance before — should intro them. Follow up: send Sarah the governance checklist.",
  "Quick chat with Ravi Patel from Southern Stack, still hiring senior devs. Ben Carter from Carter Robotics is also hiring — they compared notes on hiring. Connect them next week.",
  "Zara Hussein from Nimbus Health is looking for compliance help before their funding round. Lucy Hammond from Brightline Legal can help with compliance. Intro them, and follow up with Zara about the impact report.",
];

export default function CapturePage() {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  async function submit() {
    setBusy(true); setError(""); setResult(null);
    try {
      setResult(await api("/api/capture", { method: "POST", body: JSON.stringify({ text, source_type: "paste" }) }));
      setText("");
    } catch (e: any) { setError(String(e.message || e)); }
    setBusy(false);
  }

  return (
    <>
      <h1>Signal Capture</h1>
      <p className="sub">Two minutes of rough notes in — structured relationship intelligence out.</p>
      <Explain title="What can I do here, and why is it the make-or-break?">
        <p><b>What it does:</b> paste anything — a voice-note transcript walking to the car, messy event notes, a WhatsApp thread. Relata extracts <b>who you met, what they discussed, what they need, what they can offer</b>, plus follow-up actions.</p>
        <p><b>What it doesn't do:</b> nothing goes straight into your database. Every extracted item is held in the <b>Memory Inbox</b> until you approve it — so automated extraction can never quietly corrupt your network map. Input is injection-screened and PII-redacted before any AI model sees it.</p>
        <p><b>Why it's useful:</b> the value of every event normally evaporates within 48 hours — the intro that should have happened, the member who needed help. If capture takes two minutes, it actually happens, and everything downstream (graph, intros, reports) compounds from it.</p>
      </Explain>
      <div className="card hover">
        <textarea value={text} onChange={(e) => setText(e.target.value)}
          placeholder="e.g. Sarah Chen from Kowhai Digital talked about AI governance, needs help with board reporting…" />
        <div className="chips">
          {EXAMPLES.map((ex, i) => (
            <span key={i} className="chip" onClick={() => setText(ex)}>Try example note {i + 1}</span>
          ))}
        </div>
        <div style={{ marginTop: 14, display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
          <button onClick={submit} disabled={busy || text.trim().length < 10}>{busy ? "Extracting…" : "Process note"}</button>
          <span className="kv">🛡 Injection-screened · PII auto-redacted · nothing auto-applied</span>
        </div>
        {error && <p className="warn">{error}</p>}
      </div>
      {result && (
        <div className="card" style={{ borderColor: "rgba(94,234,212,.4)" }}>
          <p style={{ marginTop: 0 }}>
            <span className="badge kind">extracted by {result.provider}</span>{" "}
            {result.pii_redacted.length > 0 && <span className="badge Low">PII redacted: {result.pii_redacted.join(", ")}</span>}
          </p>
          <p className="kv"><b>Summary:</b> {result.summary}</p>
          <p className="kv">
            <b>{result.inbox_items.filter((i: any) => i.kind === "member_update").length}</b> member updates and{" "}
            <b>{result.inbox_items.filter((i: any) => i.kind === "follow_up").length}</b> follow-ups extracted —
            waiting for your review in the <a href="/inbox" style={{ color: "var(--accent)" }}>Memory Inbox →</a>
          </p>
        </div>
      )}
    </>
  );
}
