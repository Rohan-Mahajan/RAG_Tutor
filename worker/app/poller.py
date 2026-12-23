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
from app.synth.database_flashcards import generate_flashcards_from_db
from app.synth.runner import SynthesisRunner

logger = logging.getLogger(__name__)


class JobPoller:
    """Polls for and processes jobs from the database."""

    def __init__(self, poll_interval_seconds: int = 30):
        self.poll_interval = poll_interval_seconds
        self.running = False
        self.ingest_processor = IngestProcessor()
        self.synthesis_runner = SynthesisRunner()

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
            # Process the PDF (pages, chunks, embeddings, outline)
            result = await self.ingest_processor.process(
                job_id=job.id,
                document_id=job.document_id,
                user_id=user_id,
                storage_path=storage_path,
                file_hash=document["file_sha256"]
            )

            # Run synthesis + verification for each section
            Database.update_job_progress(job.id, "synthesis", 90, "Synthesizing study items")
            supabase = Database.get_client()
            pages_data = Database.get_pages_by_document(job.document_id)
            sections_res = (
                supabase.table("sections")
                .select("*")
                .eq("document_id", job.document_id)
                .order("ordinal")
                .execute()
            )
            sections = sections_res.data or []
            logger.info(f"[poller] Starting synthesis for document={job.document_id} ({len(sections)} sections, {len(pages_data)} pages)")

            total_verified = 0
            total_partial = 0
            total_failed = 0

            for idx, sec in enumerate(sections, 1):
                logger.info(f"[poller] Section {idx}/{len(sections)}: id={sec['id']} title={sec['title']!r} pages={sec['page_start']}-{sec['page_end']}")
                supabase.table("sections").update({"status": "processing"}).eq("id", sec["id"]).execute()
                try:
                    synth_res = await self.synthesis_runner.synthesize_section(
                        section_id=sec["id"],
                        document_id=job.document_id,
                        user_id=user_id,
                        pages=pages_data,
                        section_start=sec["page_start"],
                        section_end=sec["page_end"],
                        job_id=job.id,
                    )
                    stats = synth_res.get("statistics", {})
                    total_verified += stats.get("verified", 0)
                    total_partial += stats.get("partial", 0)
                    total_failed += stats.get("failed", 0)
                    logger.info(
                        f"[poller] Section {sec['id']} done: "
                        f"verified={stats.get('verified', 0)}, partial={stats.get('partial', 0)}, failed={stats.get('failed', 0)}"
                    )
                    supabase.table("sections").update({"status": "done"}).eq("id", sec["id"]).execute()
                except Exception as sec_err:
                    logger.error(f"[poller] Section {sec['id']} synthesis failed: {sec_err}", exc_info=True)
                    supabase.table("sections").update({"status": "failed"}).eq("id", sec["id"]).execute()

            # Generate flashcards from verified items
            try:
                flashcards = generate_flashcards_from_db(job.document_id, user_id)
                logger.info(f"[poller] Generated {len(flashcards)} flashcards for document={job.document_id}")
                if flashcards:
                    for fc in flashcards:
                        if fc.get("due_at") is None:
                            fc.pop("due_at", None)
                    Database.insert_flashcards(job.document_id, flashcards)
            except Exception as fc_err:
                logger.warning(f"[poller] Flashcard generation failed for {job.document_id}: {fc_err}", exc_info=True)

            # Update document with final status
            Database.update_document_status(
                job.document_id,
                "ready",
                page_count=result["page_count"],
                stats={
                    "pages": result["page_count"],
                    "chunks": result["chunk_count"],
                    "sections": result["section_count"],
                    "verified_facts": total_verified,
                    "partial_facts": total_partial,
                    "failed_facts": total_failed,
                    "tokens_used": result.get("tokens_used", 0),
                },
            )

            # Mark job as done
            Database.mark_job_done(job.id)
            logger.info(
                f"[poller] Completed job={job.id} document={job.document_id}: "
                f"verified={total_verified}, partial={total_partial}, failed={total_failed}"
            )

        except Exception as e:
            logger.error(f"[poller] Ingest job={job.id} document={job.document_id} failed: {e}", exc_info=True)
            Database.update_document_status(job.document_id, "failed", error=str(e))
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