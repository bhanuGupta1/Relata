"use client";
/** next/dynamic does not forward refs, so the graph instance was unreachable
 *  (no physics config, no zoomToFit). This wrapper passes the ref as a plain
 *  prop instead — the documented workaround. */
import ForceGraph2D from "react-force-graph-2d";

export default function FG({ forwardedRef, ...props }: any) {
  return <ForceGraph2D ref={forwardedRef} {...props} />;
}
