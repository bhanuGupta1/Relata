"use client";
/** The standout screen (spec section 4): the living relationship graph.
 *  Hover a member to light up their world; search to fly to anyone;
 *  click an edge to trace it back to the conversation that created it. */
import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";
import Explain from "./explain";

const ForceGraph2D = dynamic(() => import("react-force-graph-2d"), { ssr: false });

const COLORS = ["#5eead4", "#818cf8", "#f472b6", "#fbbf24", "#60a5fa", "#a3e635", "#fb923c", "#e879f9"];
const EDGE_KIND_COLOR: Record<string, string> = {
  co_mention: "rgba(94,234,212,0.45)",
  co_attendance: "rgba(129,140,248,0.4)",
  interaction: "rgba(244,114,182,0.45)",
};

const nid = (x: any) => (typeof x === "object" ? x.id : x);

export default function GraphPage() {
  const fgRef = useRef<any>(null);
  const wrapRef = useRef<HTMLDivElement>(null);
  const [data, setData] = useState<any>(null);
  const [sel, setSel] = useState<any>(null);
  const [selEdge, setSelEdge] = useState<any>(null);
  const [hover, setHover] = useState<any>(null);
  const [query, setQuery] = useState("");
  const [labelAll, setLabelAll] = useState(false);
  const [size, setSize] = useState({ w: 800, h: 540 });
  const didFit = useRef(false);

  useEffect(() => {
    api("/api/graph").then(setData).catch((e) => setData({ error: String(e) }));
    const onResize = () => wrapRef.current &&
      setSize({ w: wrapRef.current.clientWidth, h: Math.max(460, window.innerHeight - 330) });
    onResize();
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  // Adjacency for hover highlighting.
  const neighbors = useMemo(() => {
    const m = new Map<number, Set<number>>();
    if (data?.edges) for (const e of data.edges) {
      const a = nid(e.source), b = nid(e.target);
      if (!m.has(a)) m.set(a, new Set());
      if (!m.has(b)) m.set(b, new Set());
      m.get(a)!.add(b); m.get(b)!.add(a);
    }
    return m;
  }, [data]);

  const focus = sel || hover;
  const focusSet = useMemo(() => {
    if (!focus) return null;
    return new Set([focus.id].concat(Array.from(neighbors.get(focus.id) || [])));
  }, [focus, neighbors]);

  const matches = useMemo(() => {
    if (!query.trim() || !data?.nodes) return [];
    const q = query.toLowerCase();
    return data.nodes.filter((n: any) =>
      n.name.toLowerCase().includes(q) || (n.company || "").toLowerCase().includes(q) ||
      (n.topics || []).some((t: string) => t.includes(q))).slice(0, 6);
  }, [query, data]);

  const flyTo = (n: any) => {
    setSel(n); setSelEdge(null); setQuery("");
    if (fgRef.current && n.x != null) {
      fgRef.current.centerAt(n.x, n.y, 700);
      fgRef.current.zoom(4.5, 700);
    }
  };

  const paintNode = useCallback((node: any, ctx: CanvasRenderingContext2D, scale: number) => {
    const r = 4 + node.centrality * 24;
    const color = node.isolated ? "#4b5563" : COLORS[(node.community + COLORS.length) % COLORS.length];
    const dimmed = focusSet && !focusSet.has(node.id);
    ctx.globalAlpha = dimmed ? 0.12 : 1;

    // soft outer glow
    if (!node.isolated && !dimmed) {
      const g = ctx.createRadialGradient(node.x, node.y, r * 0.4, node.x, node.y, r * 2.4);
      g.addColorStop(0, color + "55");
      g.addColorStop(1, "transparent");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(node.x, node.y, r * 2.4, 0, 2 * Math.PI); ctx.fill();
    }
    // body with subtle 3D shading
    const body = ctx.createRadialGradient(node.x - r * 0.35, node.y - r * 0.35, r * 0.1, node.x, node.y, r);
    body.addColorStop(0, "#ffffffcc");
    body.addColorStop(0.25, color);
    body.addColorStop(1, color);
    ctx.beginPath(); ctx.arc(node.x, node.y, r, 0, 2 * Math.PI);
    ctx.fillStyle = body; ctx.fill();

    // focus ring
    if (focus && node.id === focus.id) {
      ctx.beginPath(); ctx.arc(node.x, node.y, r + 3.5, 0, 2 * Math.PI);
      ctx.strokeStyle = "#ffffff"; ctx.lineWidth = 1.6; ctx.stroke();
    }
    // at-risk halo
    if (node.at_risk) {
      ctx.beginPath(); ctx.arc(node.x, node.y, r + 2.5, 0, 2 * Math.PI);
      ctx.setLineDash([3, 2]);
      ctx.strokeStyle = "#f87171"; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.setLineDash([]);
    }
    // labels: zoomed in, toggled on, focused, or strong connectors
    const showLabel = labelAll || scale > 1.6 || (focusSet && focusSet.has(node.id)) || node.centrality > 0.14;
    if (showLabel && !dimmed) {
      const fs = Math.max(3.2, 11 / scale);
      ctx.font = `600 ${fs}px system-ui, sans-serif`;
      const w = ctx.measureText(node.name).width;
      ctx.fillStyle = "rgba(10,13,18,0.75)";
      ctx.fillRect(node.x - w / 2 - 3 / scale, node.y + r + 3 / scale, w + 6 / scale, fs * 1.3);
      ctx.fillStyle = "#dde4ee"; ctx.textAlign = "center"; ctx.textBaseline = "top";
      ctx.fillText(node.name, node.x, node.y + r + 4.5 / scale);
    }
    ctx.globalAlpha = 1;
  }, [focus, focusSet, labelAll]);

  if (!data) return <p className="sub">Loading graph…</p>;
  if (data.error) return (
    <div className="empty"><b>API unreachable.</b><br />Start the backend: <code>cd backend && uvicorn app.main:app --reload</code><br /><span className="warn">{data.error}</span></div>
  );

  return (
    <>
      <h1>Relationship Graph</h1>
      <p className="sub">The network a great connector keeps in their head — made durable, shareable, and queryable.</p>
      <Explain title="What am I looking at, and why does it matter?">
        <p><b>Every node is a member; every edge is a real relationship</b> inferred from conversations you captured — co-mentions in notes, shared event tables, logged interactions. Nothing here was typed into a CRM; it grew out of two-minute voice notes.</p>
        <p><b>What you can do:</b> hover anyone to light up their world. Search to fly to a member. Spot <b>connectors</b> (big glowing nodes), <b>clusters</b> (colors), <b>isolated members</b> (gray) who need a deliberate introduction, and <b>at-risk members</b> (dashed red halo) before they quietly lapse. Click any edge to see exactly which conversation created it.</p>
        <p><b>Why it's useful:</b> a community's value is who-should-meet-whom. This makes that visible at a glance instead of trapped in one person's memory.</p>
      </Explain>
      <div className="row" style={{ marginBottom: 14 }}>
        <div className="card stat"><b>{data.stats.members}</b><span>members mapped</span></div>
        <div className="card stat"><b>{data.stats.edges}</b><span>relationships inferred</span></div>
        <div className="card stat"><b>{data.stats.communities}</b><span>clusters detected</span></div>
        <div className="card stat"><b>{data.stats.isolated}</b><span>isolated — need an intro</span></div>
      </div>

      <div className="graph-toolbar">
        <div className="search-wrap">
          <input value={query} onChange={(e) => setQuery(e.target.value)}
            placeholder="🔍 Find a member, company, or topic…" />
          {matches.length > 0 && (
            <div className="search-results">
              {matches.map((m: any) => (
                <div key={m.id} className="search-item" onClick={() => flyTo(m)}>
                  <b>{m.name}</b> <span>{m.company}</span>
                </div>
              ))}
            </div>
          )}
        </div>
        <label className="toggle">
          <input type="checkbox" checked={labelAll} onChange={(e) => setLabelAll(e.target.checked)} />
          <span>Show all names</span>
        </label>
        <button className="ghost" onClick={() => { setSel(null); setSelEdge(null); fgRef.current?.zoomToFit(600, 50); }}>
          ⤢ Fit view
        </button>
      </div>

      <div className="graph-wrap">
        <div className="graph-panel" ref={wrapRef}>
          <ForceGraph2D
            ref={fgRef}
            graphData={{ nodes: data.nodes, links: data.edges }}
            width={size.w} height={size.h}
            backgroundColor="rgba(0,0,0,0)"
            nodeCanvasObject={paintNode}
            nodePointerAreaPaint={(node: any, color, ctx) => {
              ctx.beginPath(); ctx.arc(node.x, node.y, 9, 0, 2 * Math.PI); ctx.fillStyle = color; ctx.fill();
            }}
            onNodeHover={(n: any) => setHover(n || null)}
            linkColor={(l: any) => {
              if (focusSet) {
                const on = focusSet.has(nid(l.source)) && focusSet.has(nid(l.target)) &&
                  (nid(l.source) === focus.id || nid(l.target) === focus.id);
                return on ? "rgba(94,234,212,0.85)" : "rgba(141,151,171,0.06)";
              }
              return EDGE_KIND_COLOR[l.kind] || "rgba(141,151,171,0.25)";
            }}
            linkWidth={(l: any) => {
              const base = Math.min(3.5, 0.6 + l.weight * 0.8);
              if (focusSet && (nid(l.source) === focus.id || nid(l.target) === focus.id)) return base + 1.2;
              return base;
            }}
            linkDirectionalParticles={(l: any) =>
              focusSet && (nid(l.source) === focus.id || nid(l.target) === focus.id) ? 3 : 0}
            linkDirectionalParticleWidth={2.4}
            linkDirectionalParticleSpeed={0.006}
            linkDirectionalParticleColor={() => "#5eead4"}
            onNodeClick={(n: any) => { setSel(n); setSelEdge(null); }}
            onLinkClick={(l: any) => { setSelEdge(l); setSel(null); }}
            onBackgroundClick={() => { setSel(null); setSelEdge(null); }}
            cooldownTicks={90}
            onEngineStop={() => {
              if (!didFit.current) { didFit.current = true; fgRef.current?.zoomToFit(700, 50); }
            }}
          />
        </div>
        <div className="side-panel">
          {sel && (
            <div className="card glow">
              <h3 style={{ marginTop: 0 }}>{sel.name}</h3>
              <p className="kv"><b>{sel.title}</b>{sel.title && sel.company ? " · " : ""}{sel.company}</p>
              {sel.at_risk && <p className="warn">⚠ At risk of disengaging — fading activity. Worth a personal check-in.</p>}
              {sel.isolated && <p className="warn">No connections yet — a deliberate introduction would change this member's experience.</p>}
              <p className="kv"><b>Talks about:</b> {(sel.topics || []).join(", ") || "—"}</p>
              <p className="kv"><b>Needs help with:</b> {(sel.needs || []).join(", ") || "—"}</p>
              <p className="kv"><b>Can help others with:</b> {(sel.offers || []).join(", ") || "—"}</p>
              <p className="kv"><b>Connections:</b> {neighbors.get(sel.id)?.size || 0} · <b>connector score:</b> {sel.centrality}</p>
            </div>
          )}
          {selEdge && (
            <div className="card glow">
              <h3 style={{ marginTop: 0 }}>{selEdge.source.name} ↔ {selEdge.target.name}</h3>
              <p className="kv"><b>Type:</b> {selEdge.kind?.replace("_", "-")} · <b>strength</b> {selEdge.weight}</p>
              <p className="kv" style={{ marginBottom: 4 }}><b>Why this edge exists (provenance):</b></p>
              {(selEdge.provenance || []).map((p: any, i: number) => (
                <div className="evidence" key={i}>{p.reason}{p.conversation_id ? ` — note #${p.conversation_id}` : ""}</div>
              ))}
            </div>
          )}
          {!sel && !selEdge && (
            <div className="card kv">
              <b>Try it:</b> hover a member to light up who they know. Click a <b>node</b> for their profile, an <b>edge</b> for the conversation that created it, or search above to fly to anyone.
              <br /><br />That click-through to evidence is the difference between a pretty graph and one you can act on.
            </div>
          )}
        </div>
      </div>
      <div className="legend">
        <span><span className="dot" style={{ background: "#5eead4" }} />color = community cluster</span>
        <span><span className="dot" style={{ background: "#4b5563" }} />gray = isolated member</span>
        <span><span className="dot" style={{ border: "2px dashed #f87171", background: "transparent" }} />dashed halo = at-risk</span>
        <span>node size = connector strength</span>
        <span style={{ color: "rgba(94,234,212,.8)" }}>teal edges = co-mention</span>
        <span style={{ color: "rgba(129,140,248,.8)" }}>indigo edges = co-attendance</span>
      </div>
    </>
  );
}
