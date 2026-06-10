"use client";
/** Signal Capture (spec section 5): effortless intake is the make-or-break.
 *  Voice dump is the primary mode — two minutes of speech walking to the car. */
import { useEffect, useRef, useState } from "react";
import { api, apiUpload } from "@/lib/api";
import Explain from "../explain";

const EXAMPLES = [
  "Sarah Chen from Kowhai Digital talked about ai governance all evening, she needs board reporting help. Jonah Te Rangi from Awa Consulting has solved ai governance before — should intro them. Follow up: send Sarah the governance checklist.",
  "Quick chat with Ravi Patel from Southern Stack, still hiring senior devs. Ben Carter from Carter Robotics is also hiring — they compared notes on hiring. Connect them next week.",
  "Zara Hussein from Nimbus Health is looking for compliance help before their funding round. Lucy Hammond from Brightline Legal can help with compliance. Intro them, and follow up with Zara about the impact report.",
];

// Pick a container the current browser can actually record (Safari has no webm).
const MIME_CANDIDATES = ["audio/webm", "audio/mp4", "audio/ogg"];
const MAX_UPLOAD_BYTES = 20 * 1024 * 1024; // mirrors the backend cap

function fmt(s: number) {
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export default function CapturePage() {
  const [mode, setMode] = useState<"text" | "voice">("text");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState("");

  // recorder state
  const [recording, setRecording] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const [clip, setClip] = useState<{ blob: Blob; url: string } | null>(null);
  const recRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const clipUrlRef = useRef<string | null>(null); // latest object URL, for unmount cleanup
  const mountedRef = useRef(true);

  useEffect(() => () => {  // unmount only: silence the recorder, stop tracks, drop the URL
    mountedRef.current = false;
    const rec = recRef.current;
    if (rec) { rec.onstop = null; rec.stream.getTracks().forEach((t) => t.stop()); }
    if (timerRef.current) clearInterval(timerRef.current);
    if (clipUrlRef.current) URL.revokeObjectURL(clipUrlRef.current);
  }, []);

  async function startRecording() {
    setError(""); setResult(null);
    if (clip) { URL.revokeObjectURL(clip.url); clipUrlRef.current = null; setClip(null); }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!mountedRef.current) { stream.getTracks().forEach((t) => t.stop()); return; }
      const mime = MIME_CANDIDATES.find((m) => MediaRecorder.isTypeSupported(m)) || "";
      const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
      chunksRef.current = [];
      rec.ondataavailable = (e) => { if (e.data.size) chunksRef.current.push(e.data); };
      rec.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: rec.mimeType || "audio/webm" });
        const url = URL.createObjectURL(blob);
        clipUrlRef.current = url;
        setClip({ blob, url });
      };
      rec.start();
      recRef.current = rec;
      setElapsed(0); setRecording(true);
      timerRef.current = setInterval(() => setElapsed((s) => s + 1), 1000);
    } catch {
      setError("Microphone unavailable — allow mic access (and use localhost or HTTPS), or paste a note instead.");
    }
  }

  function stopRecording() {
    recRef.current?.stop();
    setRecording(false);
    if (timerRef.current) clearInterval(timerRef.current);
  }

  function discard() {
    if (clip) URL.revokeObjectURL(clip.url);
    clipUrlRef.current = null;
    setClip(null); setElapsed(0);
  }

  async function submitVoice() {
    if (!clip) return;
    if (clip.blob.size > MAX_UPLOAD_BYTES) {
      setError("Recording is over the 20MB upload limit — record a shorter note.");
      return;
    }
    setBusy(true); setError(""); setResult(null);
    try {
      const ext = clip.blob.type.includes("mp4") ? "mp4" : clip.blob.type.includes("ogg") ? "ogg" : "webm";
      const form = new FormData();
      form.append("audio", clip.blob, `note.${ext}`);
      setResult(await apiUpload("/api/capture/voice", form));
      discard();
    } catch (e: any) { setError(String(e.message || e)); }
    setBusy(false);
  }

  async function submitText() {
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
        <p><b>What it does:</b> record a voice note walking to the car, or paste anything — messy event notes, a WhatsApp thread. Relata transcribes (Groq Whisper) and extracts <b>who you met, what they discussed, what they need, what they can offer</b>, plus follow-up actions.</p>
        <p><b>What it doesn't do:</b> nothing goes straight into your database. Every extracted item is held in the <b>Memory Inbox</b> until you approve it — so automated extraction can never quietly corrupt your network map. Input is injection-screened and PII-redacted before any AI model sees it.</p>
        <p><b>Why it's useful:</b> the value of every event normally evaporates within 48 hours — the intro that should have happened, the member who needed help. If capture takes two minutes, it actually happens, and everything downstream (graph, intros, reports) compounds from it.</p>
      </Explain>
      <div className="card hover">
        <div className="mode-tabs">
          <span className={`mode-tab ${mode === "text" ? "active" : ""}`} onClick={() => setMode("text")}>✏️ Paste a note</span>
          <span className={`mode-tab ${mode === "voice" ? "active" : ""}`} onClick={() => setMode("voice")}>🎙 Voice dump</span>
        </div>

        {mode === "text" && (
          <>
            <textarea value={text} onChange={(e) => setText(e.target.value)}
              placeholder="e.g. Sarah Chen from Kowhai Digital talked about AI governance, needs help with board reporting…" />
            <div className="chips">
              {EXAMPLES.map((ex, i) => (
                <span key={i} className="chip" onClick={() => setText(ex)}>Try example note {i + 1}</span>
              ))}
            </div>
            <div style={{ marginTop: 14, display: "flex", gap: 12, alignItems: "center", flexWrap: "wrap" }}>
              <button onClick={submitText} disabled={busy || text.trim().length < 10}>{busy ? "Extracting…" : "Process note"}</button>
              <span className="kv">🛡 Injection-screened · PII auto-redacted · nothing auto-applied</span>
            </div>
          </>
        )}

        {mode === "voice" && (
          <>
            <div className="recorder">
              {!recording && !clip && (
                <button onClick={startRecording} disabled={busy}>● Start recording</button>
              )}
              {recording && (
                <>
                  <span><span className="rec-dot" /><span className="rec-timer">{fmt(elapsed)}</span></span>
                  <button className="rec-stop" onClick={stopRecording}>■ Stop</button>
                </>
              )}
              {clip && !recording && (
                <>
                  <audio src={clip.url} controls preload="metadata" />
                  <button onClick={submitVoice} disabled={busy}>{busy ? "Transcribing…" : "Transcribe & process"}</button>
                  <button className="ghost" onClick={discard} disabled={busy}>Discard</button>
                </>
              )}
            </div>
            <p className="kv" style={{ marginTop: 12, marginBottom: 0 }}>
              🛡 Transcribed by Groq Whisper, then the same gates as text: injection-screened · PII auto-redacted · nothing auto-applied
            </p>
          </>
        )}
        {error && <p className="warn">{error}</p>}
      </div>
      {result && (
        <div className="card" style={{ borderColor: "rgba(94,234,212,.4)" }}>
          <p style={{ marginTop: 0 }}>
            <span className="badge kind">extracted by {result.provider}</span>{" "}
            {result.pii_redacted.length > 0 && <span className="badge Low">PII redacted: {result.pii_redacted.join(", ")}</span>}
          </p>
          {result.transcript && <p className="kv"><b>Transcript:</b> {result.transcript}</p>}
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
