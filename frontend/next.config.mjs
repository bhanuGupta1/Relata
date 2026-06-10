/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // NEXT_OUTPUT=export -> fully static build (deployable to Render static
  // sites, Cloudflare Pages, or served by FastAPI in the HF Spaces container).
  // trailingSlash makes the export emit capture/index.html etc., which both
  // Render static hosting and FastAPI StaticFiles(html=True) serve correctly.
  ...(process.env.NEXT_OUTPUT === "export" ? { output: "export", trailingSlash: true } : {}),
};
export default nextConfig;
