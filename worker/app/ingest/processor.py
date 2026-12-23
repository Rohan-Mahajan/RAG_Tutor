"""PDF ingestion processor.

Handles the full ingestion pipeline:
1. Download PDF from storage
2. Extract/OCR pages
3. Create chunks
4. Generate embeddings
5. Detect outline/sections
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import tempfile
import uuid
from pathlib import Path
from typing import Any

import pymupdf

from app.db import Database
from app.ingest import extract, ocr, pagemap, tables
from app.ingest.chunk import create_chunks
from app.ingest.embed import generate_embeddings
from app.ingest.outline import detect_outline
from app.llm.ratelimit import RateLimiter

logger = logging.getLogger(__name__)


class IngestProcessor:
    """Processes PDF ingestion jobs."""

    def __init__(self):
        self.rate_limiter = RateLimiter()

    async def process(
        self,
        job_id: str,
        document_id: str,
        user_id: str,
        storage_path: str,
        file_hash: str,
    ) -> dict[str, Any]:
        """Process a PDF ingestion job."""
        # Check if already processed
        logger.info(f"[ingest] Starting document={document_id} storage_path={storage_path}")
        existing_pages = Database.get_pages_by_document(document_id)
        if existing_pages:
            logger.info(f"[ingest] Document {document_id} already has {len(existing_pages)} pages, skipping extraction")
            pages_data = existing_pages
        else:
            # Download and process PDF
            pages_data = await self._extract_and_store_pages(
                job_id, document_id, user_id, storage_path, file_hash
            )
            logger.info(f"[ingest] Extracted and stored {len(pages_data)} pages for document {document_id}")

        # Create chunks (skip if already chunked)
        supabase = Database.get_client()
        existing_chunks = supabase.table("chunks").select("id, page_start, page_end, content").eq("document_id", document_id).execute().data or []
        if existing_chunks:
            logger.info(f"[ingest] Document {document_id} already has {len(existing_chunks)} chunks, skipping chunking/embedding")
            chunks = existing_chunks
        else:
            Database.update_job_progress(job_id, "chunking", 40, "Creating text chunks")
            chunks = await self._create_chunks(document_id, pages_data)

            # Generate embeddings
            Database.update_job_progress(job_id, "embedding", 60, "Generating embeddings")
            await self._generate_embeddings(document_id, chunks)

        # Detect outline (skip if sections already exist)
        existing_sections = supabase.table("sections").select("*").eq("document_id", document_id).order("ordinal").execute().data or []
        if existing_sections:
            logger.info(f"[ingest] Document {document_id} already has {len(existing_sections)} sections, skipping outline")
            sections = existing_sections
        else:
            Database.update_job_progress(job_id, "outline", 80, "Detecting document structure")
            sections = await self._detect_outline(document_id, pages_data)

        # Mark outline ready
        Database.update_document_status(document_id, "outline_ready", page_count=len(pages_data))
        Database.update_job_progress(job_id, "complete", 90, "Ready for synthesis")
        logger.info(
            f"[ingest] Finished ingest stage for document={document_id}: "
            f"pages={len(pages_data)}, chunks={len(chunks)}, sections={len(sections)}"
        )
        
        return {
            "page_count": len(pages_data),
            "chunk_count": len(chunks),
            "section_count": len(sections),
            "tokens_used": self.rate_limiter.get_tokens_used(),
        }

    async def _extract_and_store_pages(
        self,
        job_id: str,
        document_id: str,
        user_id: str,
        storage_path: str,
        file_hash: str,
    ) -> list[dict[str, Any]]:
        """Download PDF, extract/OCR pages, and store in database."""
        # Download PDF from storage
        Database.update_job_progress(job_id, "download", 10, "Downloading PDF")
        pdf_bytes = Database.download_pdf(storage_path)
        
        # Save to temporary file
        temp_dir = Path(tempfile.gettempdir())
        pdf_path = temp_dir / f"temp_{hashlib.md5(storage_path.encode()).hexdigest()}.pdf"
        pdf_path.write_bytes(pdf_bytes)
        
        try:
            # Extract pages
            Database.update_job_progress(job_id, "extract", 20, "Extracting text from PDF")
            pages = await self._extract_pages(pdf_path, file_hash)
            
            # Store pages in database
            pages_data = []
            for i, page in enumerate(pages):
                page_data = {
                    "document_id": document_id,
                    "pdf_index": page.pdf_index,
                    "printed_label": page.printed_label,
                    "text": page.text,
                    "text_source": page.text_source,
                    "ocr_failed": page.ocr_failed,
                }
                pages_data.append(page_data)
                
                # Update progress every 10 pages
                if i % 10 == 0:
                    percent = 20 + (i / len(pages)) * 10
                    Database.update_job_progress(
                        job_id, "extract", int(percent), f"Extracted {i}/{len(pages)} pages"
                    )
            
            Database.insert_pages(document_id, pages_data)
            logger.info(f"Stored {len(pages_data)} pages for document {document_id}")
            
            return pages_data
            
        finally:
            # Clean up temporary file
            if pdf_path.exists():
                pdf_path.unlink()

    async def _download_pdf(self, storage_path: str) -> Path:
        """Download PDF from Supabase storage to a temporary file."""
        # TODO: Implement actual download from Supabase storage
        # For now, we'll create a dummy implementation
        logger.warning("PDF download from storage not implemented yet")
        
        # Create a dummy PDF file for testing
        temp_dir = Path(tempfile.gettempdir())
        pdf_path = temp_dir / f"temp_{hashlib.md5(storage_path.encode()).hexdigest()}.pdf"
        
        # Create a simple PDF for testing
        import pymupdf
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((50, 50), "Test PDF for NurseDeck - Phase 3")
        page.insert_text((50, 100), "This is a placeholder for actual PDF content.")
        doc.save(str(pdf_path))
        doc.close()
        
        return pdf_path

    async def _extract_pages(self, pdf_path: Path, file_hash: str) -> list[Any]:
        """Extract and OCR pages from PDF."""
        # Use existing extract module
        with pymupdf.open(str(pdf_path)) as doc:
            pages = []
            for i in range(doc.page_count):
                page_no = i + 1
                fitz_page = doc[i]
                
                # Extract native text
                extracted = extract.extract_page(fitz_page, page_no)
                
                # Get printed label
                label = pagemap.printed_label(doc, i, extracted.text)
                
                # Handle OCR for scanned pages
                if extracted.scanned:
                    ocr_result = ocr.ocr_page(
                        fitz_page,
                        page_no,
                        file_hash,
                        dpi=200,
                        table_like=False,
                        use_gemini=True,
                        use_cache=True,
                    )
                    
                    # Create page object
                    page = type('Page', (), {
                        'pdf_index': page_no,
                        'printed_label': label,
                        'text': ocr_result.text,
                        'text_source': ocr_result.source,
                        'ocr_failed': ocr_result.text.strip() == '',
                    })()
                else:
                    # Create page object for native text
                    page = type('Page', (), {
                        'pdf_index': page_no,
                        'printed_label': label,
                        'text': extracted.text,
                        'text_source': 'native',
                        'ocr_failed': False,
                    })()
                
                pages.append(page)
            
            return pages

    async def _create_chunks(self, document_id: str, pages_data: list[dict]) -> list[dict[str, Any]]:
        """Create chunks from pages."""
        # Group pages by their text
        pages_text = [p["text"] for p in pages_data]
        page_indices = [p["pdf_index"] for p in pages_data]
        
        # Create chunks
        chunks = create_chunks(pages_text, page_indices)
        
        # Prepare for database insertion
        chunk_data = []
        for i, chunk in enumerate(chunks):
            chunk_data.append({
                "id": str(uuid.uuid4()),  # Generate UUID for chunk
                "document_id": document_id,
                "page_start": chunk.page_start,
                "page_end": chunk.page_end,
                "content": chunk.text,
            })
        
        # Insert chunks
        Database.insert_chunks(document_id, chunk_data)
        logger.info(f"Created {len(chunk_data)} chunks for document {document_id}")
        
        return chunk_data

    async def _generate_embeddings(self, document_id: str, chunks: list[dict]) -> None:
        """Generate embeddings for chunks."""
        if not chunks:
            logger.warning(f"[ingest] No chunks to embed for document {document_id}")
            return

        chunk_texts = [chunk["content"] for chunk in chunks]
        chunk_ids = [chunk["id"] for chunk in chunks]

        logger.info(f"[ingest] Generating embeddings for {len(chunk_texts)} chunks (document={document_id})")
        embeddings = await generate_embeddings(chunk_texts)

        supabase = Database.get_client()
        updated_count = 0
        for chunk_id, embedding in zip(chunk_ids, embeddings):
            if embedding:
                try:
                    supabase.table("chunks").update({"embedding": embedding}).eq("id", chunk_id).execute()
                    updated_count += 1
                except Exception as e:
                    logger.error(f"[ingest] Failed to update chunk {chunk_id} with embedding: {e}")

        logger.info(f"[ingest] Updated embeddings for {updated_count}/{len(chunks)} chunks")

    async def _detect_outline(self, document_id: str, pages_data: list[dict]) -> list[dict[str, Any]]:
        """Detect document outline/sections."""
        # Get page texts and indices
        page_texts = [p["text"] for p in pages_data]
        page_indices = [p["pdf_index"] for p in pages_data]
        
        # Detect outline
        sections = detect_outline(page_texts, page_indices)
        
        # Prepare for database insertion
        section_data = []
        for i, section in enumerate(sections):
            section_data.append({
                "document_id": document_id,
                "ordinal": i + 1,
                "title": section.title,
                "page_start": section.page_start,
                "page_end": section.page_end,
                "status": "pending",
            })
        
        # Insert sections
        Database.insert_sections(document_id, section_data)
        logger.info(f"Detected {len(section_data)} sections for document {document_id}")
        
        return section_data