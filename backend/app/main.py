from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
