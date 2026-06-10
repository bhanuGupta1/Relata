# Relata — Relationship Intelligence OS

AI OS that turns community conversations into trusted introductions and measurable outcomes, with a human approving everything people-facing. Full product spec: `../Relata_Capstone_Spec.md` (read it before any significant feature work — it is the source of truth for scope, architecture, and the trust principles).

## Non-negotiable principles (from the spec)

1. **Human-in-the-loop everywhere.** Nothing people-facing auto-sends. Extraction lands in the Memory Inbox; intros land in the approval queue. Never bypass these gates.
2. **Evidence-backed AI.** Every suggestion carries source references and a confidence band computed from real signals (corroboration, topic overlap, freshness, tie context) — never a model-invented number.
3. **Trust & safety in the request path.** Injection screening and PII redaction run before any model call (`backend/app/ai/safety.py`).
4. **$0 infrastructure.** Free tiers only: Groq (inference), SQLite→Supabase free (DB), Cloudflare Pages (frontend), GitHub Actions (CI). Never add paid dependencies.

## Repo layout

- `backend/` — FastAPI + SQLAlchemy (SQLite via `DATABASE_URL`, Postgres-ready). Core loop: `routers/capture.py` → `routers/inbox.py` → `services/graph.py` (NetworkX) → `services/suggestions.py` (confidence engine) → `routers/reports.py`.
- `backend/app/ai/provider.py` — model abstraction. `GroqProvider` (OpenAI-compatible) with `MockProvider` fallback when `GROQ_API_KEY` is empty. Extraction uses `llama-3.1-8b-instant` (14.4K req/day free), drafting uses `llama-3.3-70b-versatile` (1K req/day free). Groq free limits are org-level: 30 req/min — batch and cache accordingly.
- `backend/seed.py` — fictional demo dataset (25 members, 3 events, ~40 notes). Re-run any time; it wipes and recreates.
- `frontend/` — Next.js 14 app router, plain CSS (`app/globals.css`), `react-force-graph-2d` for the graph. API URL via `NEXT_PUBLIC_API_URL`.
- `.claude/agents/adversarial-reviewer.md` — adversarial review agent. Run it on every meaningful diff (see Workflow).

## Run

```bash
# backend (Python 3.10+)
cd backend && pip install -r requirements.txt
python seed.py
uvicorn app.main:app --reload --port 8000

# frontend
cd frontend && npm install && npm run dev   # http://localhost:3000

# sanity-check the Groq key + models
cd backend && python scripts/check_groq.py
```

`backend/.env` holds `GROQ_API_KEY` (gitignored). Empty key = mock provider; everything still works.

## Workflow (autonomous sessions)

1. Plan against the spec's vertical slice (section 17). Depth on the core loop beats breadth.
2. Implement with tests. Backend tests: `cd backend && pytest`. Always run the seed + a manual loop check (capture → approve → generate → approve → report) before declaring done.
3. **Adversarial review every change**: run `/codex-review` (defined in `.claude/commands/codex-review.md`) before committing — it runs Codex CLI and the `adversarial-reviewer` agent on the diff and reconciles both. In autonomous sessions, treat any BLOCKER as a hard stop: fix it and re-review before committing. Fix or explicitly justify every finding.
4. **Commit rules (strict):**
   - Bhanu Gupta is the sole author. NEVER add `Co-Authored-By: Claude`, any "Generated with Claude Code" lines, or any AI attribution to commit messages or code comments.
   - Commit small and often: one logical change per commit (a function, a route, a test file, a config tweak — each its own commit). Prefer 5 small commits over 1 large one.
   - Conventional commit messages (`feat:`, `fix:`, `test:`, `refactor:`, `docs:`, `chore:`), subject ≤ 72 chars, body only when the why isn't obvious.
   - CI (`.github/workflows/ci.yml`) must be green; never commit secrets or `.env`.

## Roadmap (priority order — the capstone vertical slice)

1. ~~Voice capture~~ ✅ done — `POST /api/capture/voice` (Groq `whisper-large-v3-turbo`, mock fallback returns a canned transcript) + MediaRecorder UI on the capture page. Transcripts run through the same injection-screen → PII-redact → extract → inbox pipeline as text (see known issue on raw audio below).
2. Injection screening upgrade: `meta-llama/llama-prompt-guard-2-86m` via Groq ahead of pattern rules.
3. RAG knowledge vault: pgvector (after Supabase migration) or sqlite-vec interim; per-context namespaces.
4. Eval harness: DeepEval golden set for intro suggestions; calibration check (do High cards outperform Low? scikit-learn Brier score) wired into CI.
5. Auth + tenants: Supabase auth; add `tenant_id` to all tables (models already shaped for it).
6. Playwright E2E over the demo path (spec section 16).
7. Event Impact Report polish: per-event filtering UI, exportable artifact.
8. Deploy (configs already in repo): **Render blueprint** `render.yaml` — free `relata-api` (FastAPI, seeds on start) + free `relata-app` (static Next export). Alternative: **HF Spaces** via root `Dockerfile` (single container, frontend served by FastAPI on :7860). `keep-warm.yml` pings the API every 10 min once `RENDER_API_URL` repo variable is set. Free Render has no persistent disk — `SEED_ON_START=1` reseeds the demo DB; switch to Supabase Postgres + `SEED_ON_START=0` for persistence.

## Known issues / honest notes

- Entity resolution is rapidfuzz + same-company rule; first-name-only mentions ("Jonah") can score below the match threshold and create a near-duplicate — the Memory Inbox surfaces match_kind so the human catches it. Upgrade path: dedupe/Splink (spec section 11), or a merge-members admin action.
- MockProvider extraction is regex-heuristic; it exists so the app runs without a key, not for quality. Its `transcribe()` returns a canned transcript regardless of the audio — fine for demoing the loop, but the resulting "evidence" is fabricated in mock mode.
- Voice capture cannot PII-redact raw audio: spoken emails/phone numbers reach Groq Whisper unredacted. Injection screening and PII redaction apply from the transcript onward. Audio is sniffed (magic bytes) and size-capped, but the trust guarantee for voice is weaker than for text.
- SQLite can fail with `disk I/O error` on network-mounted filesystems; run from a local disk or set `DATABASE_URL`.
- No auth yet — do not deploy publicly before roadmap item 5.
