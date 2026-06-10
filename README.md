# Relata — Relationship Intelligence OS (prototype)

Turns community conversations into trusted introductions and measurable outcomes, with a human approving everything people-facing. This is the working prototype of the capstone vertical slice — built to be continued, not thrown away. Spec: `../Relata_Capstone_Spec.md`. Agent handbook: `CLAUDE.md`.

## Quick start

```bash
# 1. backend
cd backend
pip install -r requirements.txt
cp .env.example .env            # add your GROQ_API_KEY (works without one too, on the mock provider)
python scripts/check_groq.py    # optional: verify key + models
python seed.py                  # 25 fictional members, 3 events, ~40 notes
uvicorn app.main:app --reload --port 8000

# 2. frontend (second terminal)
cd frontend
npm install
npm run dev                     # open http://localhost:3000
```

## The demo loop (spec section 16)

1. **Relationship Graph** (home) — the seeded network: clusters, isolated members, at-risk halos. Click any edge: provenance back to the conversation that created it.
2. **Signal Capture** — record a voice note (transcribed by Groq Whisper; the browser mic needs localhost or HTTPS) or paste a rough note ("Sarah Chen from Kowhai Digital talked about ai governance, needs board reporting help…"). Text input is injection-screened and PII-redacted before any model sees it; voice is screened and redacted from the transcript onward (the raw audio necessarily reaches the transcription service first — see Known issues in `CLAUDE.md`). Without a `GROQ_API_KEY` the mock provider returns a canned demo transcript so the voice loop still works.
3. **Memory Inbox** — approve or dismiss every extracted item. Nothing reaches the graph without you.
4. **Intro Queue** — generate evidence-backed introduction cards with computed (auditable) confidence. Approve one: a warm intro is drafted *after* approval. Low confidence never pre-drafts.
5. **Impact Report** — the proof artifact: captures, approvals, intros, re-engagements, topics.

## Tests

```bash
cd backend && pytest      # full core-loop E2E on the mock provider
```

## Deploy (free)

**Render (recommended)** — push the repo to GitHub, then Render dashboard → New → Blueprint → pick the repo. `render.yaml` creates `relata-api` (FastAPI, auto-seeds the demo DB) and `relata-app` (static frontend). Set `GROQ_API_KEY` on relata-api in the dashboard. The free API spins down when idle; set the `RENDER_API_URL` GitHub repo variable to enable the keep-warm cron (`.github/workflows/keep-warm.yml`).

**Hugging Face Spaces (alternative)** — create a Space with the Docker SDK, push this repo to it, add `GROQ_API_KEY` as a Space secret. The root `Dockerfile` serves frontend + API from one container on :7860.

Both reseed the fictional dataset on restart (`SEED_ON_START=1`) — ideal for demos. For persistence, point `DATABASE_URL` at a free Supabase Postgres and set `SEED_ON_START=0`.

## Continuing in Claude Code

Open this repo in Claude Code. `CLAUDE.md` carries the principles, roadmap, and workflow (including adversarial review via `.claude/agents/adversarial-reviewer.md` and optional Codex CLI cross-review). Everything runs on free tiers by design.
