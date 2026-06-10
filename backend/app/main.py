from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .db import Base, engine
from .routers import capture, graph, inbox, members, reports, suggestions

Base.metadata.create_all(engine)

app = FastAPI(title="Relata API", version="0.1.0",
              description="Relationship Intelligence OS — prototype of the core loop")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"], allow_headers=["*"],
)

# Bound request bodies before any multipart parsing (no auth yet, free-tier
# single worker: one giant upload must not eat the dyno). Chunked uploads
# without Content-Length are rejected on the upload route outright.
MAX_BODY_BYTES = 21 * 1024 * 1024  # capture.MAX_AUDIO_BYTES + multipart overhead


@app.middleware("http")
async def limit_body_size(request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length")
        if length is None and request.url.path.startswith("/api/capture/voice"):
            return JSONResponse({"detail": "Content-Length required"}, status_code=411)
        if length:
            try:
                too_big = int(length) > MAX_BODY_BYTES
            except ValueError:
                return JSONResponse({"detail": "Invalid Content-Length"}, status_code=400)
            if too_big:
                return JSONResponse({"detail": "Request body too large"}, status_code=413)
    return await call_next(request)

for r in (capture, inbox, graph, suggestions, reports, members):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    from .ai.provider import get_provider
    return {"status": "ok", "provider": get_provider().name}


# Single-container deploys (HF Spaces): serve the static frontend export if
# present. Mounted last so /api/* routes win.
import os  # noqa: E402

_static = os.environ.get("STATIC_DIR", "static")
if os.path.isdir(_static):
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=_static, html=True), name="frontend")
