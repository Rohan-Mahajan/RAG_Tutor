"""Job poller and processor.

Runs as a background task in the FastAPI app.
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from app.db import Database, JobRow
from app.ingest.processor import IngestProcessor

logger = logging.getLogger(__name__)


class JobPoller:
    """Polls for and processes jobs from the database."""

    def __init__(self, poll_interval_seconds: int = 30):
        self.poll_interval = poll_interval_seconds
        self.running = False
        self.ingest_processor = IngestProcessor()

    async def start(self) -> None:
        """Start the polling loop."""
        self.running = True
        logger.info("Job poller started")
        
        while self.running:
            try:
                await self._poll_once()
            except Exception as e:
                logger.error(f"Error in poller loop: {e}", exc_info=True)
            
            await asyncio.sleep(self.poll_interval)

    async def stop(self) -> None:
        """Stop the polling loop."""
        self.running = False
        logger.info("Job poller stopped")

    async def _poll_once(self) -> None:
        """Check for and process one job."""
        # Claim a job (synchronous because database calls are blocking)
        job = Database.claim_next_job()
        if not job:
            return
        
        logger.info(f"Claimed job {job.id} of type {job.type} for document {job.document_id}")
        
        try:
            if job.type == "ingest":
                await self._process_ingest_job(job)
            else:
                logger.warning(f"Unknown job type: {job.type}")
                Database.mark_job_failed(job.id, f"Unknown job type: {job.type}")
                
        except Exception as e:
            logger.error(f"Failed to process job {job.id}: {e}", exc_info=True)
            Database.mark_job_failed(job.id, str(e))

    async def _process_ingest_job(self, job: JobRow) -> None:
        """Process an ingestion job."""
        # Get document details
        document = Database.get_document(job.document_id)
        if not document:
            Database.mark_job_failed(job.id, f"Document {job.document_id} not found")
            return
        
        user_id = document["user_id"]
        storage_path = document["storage_path"]
        
        # Update document status
        Database.update_document_status(job.document_id, "processing")
        
        try:
            # Process the PDF
            result = await self.ingest_processor.process(
                job_id=job.id,
                document_id=job.document_id,
                user_id=user_id,
                storage_path=storage_path,
                file_hash=document["file_sha256"]
            )
            
            # Update document with final status
            Database.update_document_status(
                job.document_id,
                "ready",
                stats={
                    "pages": result["page_count"],
                    "chunks": result["chunk_count"],
                    "sections": result["section_count"],
                    "verified_facts": 0,  # Will be filled in Phase 4
                    "failed_facts": 0,
                    "tokens_used": result.get("tokens_used", 0)
                }
            )
            
            # Mark job as done
            Database.mark_job_done(job.id)
            logger.info(f"Completed ingestion job {job.id}")
            
        except Exception as e:
            # Update document status to failed
            Database.update_document_status(job.document_id, "failed", {"error": str(e)})
            raise  # Re-raise so outer handler can mark job failed


# Global poller instance
_poller: JobPoller | None = None


def get_poller() -> JobPoller:
    """Get or create the global poller instance."""
    global _poller
    if _poller is None:
        _poller = JobPoller()
    return _poller


async def start_poller() -> None:
    """Start the poller (called from FastAPI startup)."""
    await get_poller().start()


async def stop_poller() -> None:
    """Stop the poller (called from FastAPI shutdown)."""
    if _poller:
        await _poller.stop()