"""NurseDeck worker API (Phase 3 - Ingestion Worker).

Endpoints:
  GET /health -> 200 while the process is up.
  GET /documents/{id}/progress -> Job progress
  POST /jobs/poll -> Internal job poller endpoint
"""

import asyncio
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from app.db import Database
from app.poller import start_poller, stop_poller

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="NurseDeck Worker", version="0.3.0")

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


@app.on_event("startup")
async def startup_event():
    """Start background tasks on startup."""
    logger.info("Starting NurseDeck worker")
    
    # Start the job poller
    asyncio.create_task(start_poller())
    logger.info("Job poller started")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Stopping NurseDeck worker")
    await stop_poller()


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check. Render health checks and the keep-alive cron call this."""
    return {"status": "ok", "service": "nursedeck-worker", "phase": "3"}


@app.get("/documents/{document_id}/progress")
async def get_progress(document_id: str):
    """Get progress for a document's ingestion job.
    
    The web app polls this every 20 seconds while a job is active to keep
    the Render instance awake during processing.
    """
    try:
        # Get the latest job for this document
        supabase = Database.get_client()
        result = supabase.table("jobs").select("*").eq("document_id", document_id).order("created_at", desc=True).limit(1).execute()
        
        if not result.data:
            raise HTTPException(status_code=404, detail="No job found for document")
        
        job = result.data[0]
        return {
            "job_id": job["id"],
            "status": job["status"],
            "progress": job.get("progress", {}),
            "error": job.get("error"),
        }
        
    except Exception as e:
        logger.error(f"Error getting progress for {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/jobs/poll")
async def poll_jobs():
    """Internal endpoint to trigger immediate job polling.
    
    Used for testing and manual triggers. In production, the background
    poller handles this automatically.
    """
    try:
        # Trigger one poll cycle
        from app.poller import get_poller
        poller = get_poller()
        await poller._poll_once()
        return {"status": "polled"}
        
    except Exception as e:
        logger.error(f"Error polling jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))
