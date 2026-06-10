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
