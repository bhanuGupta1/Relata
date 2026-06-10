# Single-container deploy — used for Hugging Face Spaces (Docker SDK).
# Builds the static frontend, then serves frontend + API from FastAPI on :7860.
#
# HF Spaces setup: create a Space -> Docker SDK -> push this repo to it.
# Add GROQ_API_KEY as a Space secret (Settings -> Variables and secrets).

FROM node:20-slim AS frontend
WORKDIR /fe
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ .
ENV NEXT_OUTPUT=export
ENV NEXT_PUBLIC_API_URL=""
RUN npm run build

FROM python:3.11-slim
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
COPY --from=frontend /fe/out ./static

# /tmp is writable for any uid (HF Spaces runs non-root); demo DB reseeds on start.
ENV DATABASE_URL=sqlite:////tmp/relata.db \
    SEED_ON_START=1 \
    CORS_ORIGINS="*" \
    PORT=7860
EXPOSE 7860
CMD ["bash", "start.sh"]
