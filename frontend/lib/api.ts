// Resolution order:
// 1. NEXT_PUBLIC_API_URL (baked at build time; set in render.yaml / Dockerfile)
// 2. "" (same-origin, single-container deploys like HF Spaces)
// 3. localhost:8000 for local dev
// Production API (Render). Runtime fallback so a missing build-time env var
// can never break the deployed app.
const PROD_API = "https://relata-api.onrender.com";

export const API =
  process.env.NEXT_PUBLIC_API_URL
    ? process.env.NEXT_PUBLIC_API_URL
    : typeof window !== "undefined" && window.location.hostname !== "localhost"
      ? PROD_API
      : "http://localhost:8000";

export async function api<T = any>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    ...init,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json();
}

// Multipart upload: no Content-Type header — the browser sets the boundary.
export async function apiUpload<T = any>(path: string, form: FormData): Promise<T> {
  const res = await fetch(`${API}${path}`, { method: "POST", body: form, cache: "no-store" });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json();
}
