"""Database layer for the worker.

Uses Supabase service-role key, which bypasses RLS.
"""
from __future__ import annotations

import os
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Generator

from supabase import Client, create_client

# Database connection singleton
_supabase: Client | None = None


def get_client() -> Client:
    """Return the Supabase client with service-role key."""
    global _supabase
    if _supabase is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
        _supabase = create_client(url, key)
    return _supabase


@contextmanager
def transaction() -> Generator[Client, None, None]:
    """Context manager for database operations.

    Note: Supabase Postgres does not expose a traditional transaction API via the
    REST/Realtime client. This is a no-op wrapper that returns the client;
    we rely on individual INSERT/UPDATE statements being atomic.
    """
    yield get_client()


@dataclass
class JobRow:
    id: str
    document_id: str
    type: str
    status: str
    attempts: int
    progress: dict[str, Any]
    locked_at: datetime | None


class Database:
    """High-level database operations for the worker."""

    @staticmethod
    def claim_next_job() -> JobRow | None:
        """Claim the next queued job with SKIP LOCKED pattern.

        Returns:
            JobRow if a job was claimed, None if no jobs available.
        """
        supabase = get_client()
        
        # First, lock and claim a job
        query = """
            WITH claimed AS (
                SELECT id
                FROM jobs
                WHERE status = 'queued'
                AND (locked_at IS NULL OR locked_at < now() - interval '30 minutes')
                ORDER BY created_at
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            UPDATE jobs j
            SET status = 'running',
                attempts = attempts + 1,
                locked_at = now(),
                progress = jsonb_set(
                    COALESCE(progress, '{}'::jsonb),
                    '{stage}',
                    '"claiming"'
                )
            FROM claimed c
            WHERE j.id = c.id
            RETURNING j.*
        """
        
        result = supabase.rpc("execute_sql", {"sql": query}).execute()
        if not result.data:
            return None
            
        row = result.data[0]
        return JobRow(
            id=row["id"],
            document_id=row["document_id"],
            type=row["type"],
            status=row["status"],
            attempts=row["attempts"],
            progress=row["progress"] or {},
            locked_at=datetime.fromisoformat(row["locked_at"]) if row["locked_at"] else None
        )

    @staticmethod
    def update_job_progress(job_id: str, stage: str, percent: int, message: str) -> None:
        """Update job progress."""
        supabase = get_client()
        supabase.table("jobs").update({
            "progress": {
                "stage": stage,
                "percent": percent,
                "message": message,
                "updated_at": datetime.now().isoformat()
            }
        }).eq("id", job_id).execute()

    @staticmethod
    def mark_job_done(job_id: str) -> None:
        """Mark job as completed successfully."""
        supabase = get_client()
        supabase.table("jobs").update({
            "status": "done",
            "progress": {
                "stage": "done",
                "percent": 100,
                "message": "Processing completed",
                "updated_at": datetime.now().isoformat()
            },
            "locked_at": None
        }).eq("id", job_id).execute()

    @staticmethod
    def mark_job_failed(job_id: str, error: str) -> None:
        """Mark job as failed with error."""
        supabase = get_client()
        supabase.table("jobs").update({
            "status": "failed",
            "error": error[:500],  # Truncate long errors
            "locked_at": None
        }).eq("id", job_id).execute()

    @staticmethod
    def get_document(document_id: str) -> dict[str, Any] | None:
        """Get document details."""
        supabase = get_client()
        result = supabase.table("documents").select("*").eq("id", document_id).execute()
        return result.data[0] if result.data else None

    @staticmethod
    def update_document_status(document_id: str, status: str, stats: dict[str, Any] | None = None) -> None:
        """Update document status and optionally stats."""
        update_data = {"status": status}
        if stats is not None:
            update_data["stats"] = stats
            
        supabase = get_client()
        supabase.table("documents").update(update_data).eq("id", document_id).execute()

    @staticmethod
    def insert_pages(document_id: str, pages: list[dict[str, Any]]) -> None:
        """Insert pages for a document."""
        if not pages:
            return
            
        supabase = get_client()
        supabase.table("pages").insert(pages).execute()

    @staticmethod
    def insert_chunks(document_id: str, chunks: list[dict[str, Any]]) -> None:
        """Insert chunks for a document."""
        if not chunks:
            return
            
        supabase = get_client()
        supabase.table("chunks").insert(chunks).execute()

    @staticmethod
    def insert_sections(document_id: str, sections: list[dict[str, Any]]) -> None:
        """Insert sections for a document."""
        if not sections:
            return
            
        supabase = get_client()
        supabase.table("sections").insert(sections).execute()

    @staticmethod
    def get_pages_by_document(document_id: str) -> list[dict[str, Any]]:
        """Get all pages for a document."""
        supabase = get_client()
        result = supabase.table("pages").select("*").eq("document_id", document_id).order("pdf_index").execute()
        return result.data

    @staticmethod
    def log_usage(
        user_id: str,
        document_id: str | None,
        model: str,
        input_tokens: int,
        output_tokens: int
    ) -> None:
        """Log token usage for quota tracking."""
        supabase = get_client()
        supabase.table("usage_log").insert({
            "user_id": user_id,
            "document_id": document_id,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens
        }).execute()