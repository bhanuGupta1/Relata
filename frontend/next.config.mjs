/** @type {import('next').NextConfig} */
const nextConfig = {
  // Strict Mode double-mounts components in dev, which stacks two ForceGraph
  // canvases — one renders, the other catches the mouse, so hover/click land
  // on a different (invisible) layout. Off until the graph is isolated from it.
  reactStrictMode: false,
  // NEXT_OUTPUT=export -> fully static build (deployable to Render static
  // sites, Cloudflare Pages, or served by FastAPI in the HF Spaces container).
  // trailingSlash makes the export emit capture/index.html etc., which both
  // Render static hosting and FastAPI StaticFiles(html=True) serve correctly.
  ...(process.env.NEXT_OUTPUT === "export" ? { output: "export", trailingSlash: true } : {}),
};
export default nextConfig;
