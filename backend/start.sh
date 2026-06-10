#!/usr/bin/env bash
# Production start (Render / HF Spaces). Seeds the demo dataset when asked.
set -e
if [ "${SEED_ON_START:-0}" = "1" ]; then
  python seed.py
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
