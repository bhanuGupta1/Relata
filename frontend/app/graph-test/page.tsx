"use client";
/** Diagnostic page: the same graph data with ZERO customization — default
 *  rendering, default physics, default hit detection. If hover works here
 *  but not on the main page, the bug is in our customizations; if it's
 *  broken here too, it's environmental (canvas offset / zoom / scroll). */
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

const FG = dynamic(() => import("../fg"), { ssr: false });

export default function GraphTest() {
  const [gd, setGd] = useState<any>(null);
  const [hovered, setHovered] = useState<string>("—");

  useEffect(() => {
    api("/api/graph").then((d) =>
      setGd({
        nodes: d.nodes.map((n: any) => ({ id: n.id, name: n.name })),
        links: d.edges.map((e: any) => ({ source: e.source, target: e.target })),
      }));
  }, []);

  if (!gd) return <p className="sub">Loading…</p>;
  return (
    <>
      <h1>Graph test (defaults only)</h1>
      <p className="sub">Hovering: <b style={{ color: "var(--accent)" }}>{hovered}</b> — sweep the cursor across ALL bubbles; this readout should name every one you touch.</p>
      <div style={{ border: "1px solid var(--border)", borderRadius: 12, overflow: "hidden" }}>
        <FG
          graphData={gd}
          width={900}
          height={560}
          nodeLabel="name"
          onNodeHover={(n: any) => setHovered(n ? n.name : "—")}
          onNodeClick={(n: any) => alert(`clicked: ${n.name}`)}
        />
      </div>
    </>
  );
}
