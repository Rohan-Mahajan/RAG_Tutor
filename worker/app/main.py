"""NurseDeck worker API (Phase 0 skeleton).

Endpoints:
  GET /health -> 200 while the process is up.
The job poller, ingestion, synthesis and RAG services arrive in later phases.
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

app = FastAPI(title="NurseDeck Worker", version="0.1.0")

# Only the web origins listed in WEB_ORIGINS may call this API from a browser.
_origins = [
    origin.strip()
    for origin in os.environ.get("WEB_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check. Render health checks and the keep-alive cron call this."""
    return {"status": "ok", "service": "nursedeck-worker"}
