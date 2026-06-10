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
