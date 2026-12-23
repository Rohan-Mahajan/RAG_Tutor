"""Section synthesis runner.

This module orchestrates the synthesis of clinical facts from PDF sections
using Gemini's structured output capabilities.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from app.db import Database
from app.ingest.chunk import Chunk
from app.synth import prompts, schemas
from app.synth.schemas import SynthesisOutput
from app.verify import verify_item

logger = logging.getLogger(__name__)


class SynthesisRunner:
    """Runs synthesis for a section."""
    
    def __init__(self):
        self.synth_pages_per_call = int(
            __import__("os").environ.get("SYNTH_PAGES_PER_CALL", "8")
        )
    
    async def synthesize_section(
        self,
        section_id: str,
        document_id: str,
        user_id: str,
        pages: list[dict[str, Any]],
        section_start: int,
        section_end: int,
        job_id: str | None = None,
    ) -> dict[str, Any]:
        """Synthesize and verify a section of the PDF."""
        logger.info(f"Synthesizing section {section_id} (pages {section_start}-{section_end})")

        section_pages = [
            p for p in pages
            if section_start <= p["pdf_index"] <= section_end and p.get("text", "").strip()
        ]

        if not section_pages:
            logger.warning(f"No pages found for section {section_id}")
            return {
                "status": "skipped",
                "items": [],
                "errors": ["No pages in section"],
                "statistics": {"total_items": 0, "verified": 0, "failed": 0, "partial": 0},
            }

        pages_dict: dict[int, str] = {
            p["pdf_index"]: p["text"] for p in pages if p.get("text")
        }

        batches = [
            section_pages[i:i + self.synth_pages_per_call]
            for i in range(0, len(section_pages), self.synth_pages_per_call)
        ]

        all_results: list[dict[str, Any]] = []
        errors: list[str] = []

        for i, page_batch in enumerate(batches):
            try:
                batch_items = await self._process_page_batch(
                    page_batch, document_id, user_id, section_id
                )

                # Verify non-intuition items first, then intuition items against them
                non_intuition = [it for it in batch_items if it["kind"] != "intuition"]
                for item in batch_items:
                    res = verify_item(
                        item_type=item["kind"],
                        item_data=item["payload"],
                        citations=item["citations"],
                        pages=pages_dict,
                        section_items=non_intuition if item["kind"] == "intuition" else None,
                    )
                    item["verification_status"] = res.status
                    item["verification_detail"] = res.details

                all_results.extend(batch_items)

                if job_id:
                    progress = int(90 + ((i + 1) / len(batches)) * 8)
                    Database.update_job_progress(
                        job_id,
                        "synthesis",
                        progress,
                        f"Synthesized batch {i + 1}/{len(batches)}",
                    )
            except Exception as e:
                logger.error(f"Error processing batch {i} for section {section_id}: {e}", exc_info=True)
                errors.append(str(e))

        if all_results:
            Database.insert_items(document_id, all_results)

        verified = sum(1 for r in all_results if r.get("verification_status") == "verified")
        failed = sum(1 for r in all_results if r.get("verification_status") == "failed")
        partial = sum(1 for r in all_results if r.get("verification_status") == "partial")

        return {
            "status": "completed" if not errors else "partial",
            "items": all_results,
            "errors": errors,
            "statistics": {
                "total_items": len(all_results),
                "verified": verified,
                "failed": failed,
                "partial": partial,
            },
        }
    
    def _chunk_section(
        self,
        page_texts: list[str],
        page_indices: list[int],
    ) -> list[Chunk]:
        """Chunk section pages.
        
        Args:
            page_texts: Page texts
            page_indices: Page indices
            
        Returns:
            List of chunks
        """
        from app.ingest.chunk import create_chunks
        
        return create_chunks(page_texts, page_indices)
    
    def _batch_chunks(
        self,
        chunks: list[Chunk],
        batch_size: int,
    ) -> list[list[Chunk]]:
        """Batch chunks for processing.
        
        Args:
            chunks: List of chunks
            batch_size: Size of each batch
            
        Returns:
            List of chunk batches
        """
        batches = []
        for i in range(0, len(chunks), batch_size):
            batches.append(chunks[i:i + batch_size])
        return batches
    
    async def _process_page_batch(
        self,
        page_batch: list[dict[str, Any]],
        document_id: str,
        user_id: str,
        section_id: str,
    ) -> list[dict[str, Any]]:
        """Process a batch of pages through Gemini structured synthesis."""
        import json
        import os
        from google import genai

        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not set")

        client = genai.Client(api_key=api_key)

        pages_text = [p["text"] for p in page_batch]
        page_indices = [p["pdf_index"] for p in page_batch]

        prompt = prompts.build_synthesis_prompt(pages_text, page_indices)
        model = os.environ.get("GEMINI_MODEL_SYNTH", "gemini-3.8-flash")
        logger.info(f"[synth] Calling model={model} for section={section_id} pages={page_indices}")

        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": SynthesisOutput,
                },
            )

            if response.parsed:
                output = response.parsed
            else:
                output = SynthesisOutput.model_validate(json.loads(response.text))

            items = self._convert_to_items(
                output, document_id, section_id, user_id
            )
            logger.info(f"[synth] Model returned {len(items)} items for section={section_id} pages={page_indices}")
            return items

        except Exception as e:
            logger.error(f"[synth] Error calling Gemini (model={model}, section={section_id}): {e}", exc_info=True)
            raise
    
    def _convert_to_items(
        self,
        output: SynthesisOutput,
        document_id: str,
        section_id: str,
        user_id: str,
    ) -> list[dict[str, Any]]:
        """Convert synthesis output to database items.
        
        Args:
            output: Synthesis output
            document_id: Document ID
            section_id: Section ID
            user_id: User ID
            
        Returns:
            List of item dicts
        """
        items = []
        ordinal = 0
        
        # Key points
        for point in output.key_points:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "key_point",
                "tier": "derived",
                "high_yield": point.high_yield,
                "payload": {
                    "text": point.text,
                },
                "citations": [c.model_dump() for c in point.citations],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Tables
        for table in output.tables:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "table",
                "tier": table.tier,
                "high_yield": False,
                "payload": {
                    "title": table.title,
                    "columns": table.columns,
                    "rows": [r.model_dump() if hasattr(r, "model_dump") else r for r in table.rows],
                },
                "citations": [c.model_dump() for c in table.citations],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Dosages
        for dosage in output.dosages:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "dosage",
                "tier": "source",
                "high_yield": dosage.high_yield,
                "payload": {
                    "drug": dosage.drug,
                    "indication": dosage.indication,
                    "dose": dosage.dose,
                    "route": dosage.route,
                    "frequency": dosage.frequency,
                    "max_dose": dosage.max_dose,
                    "nursing_considerations": dosage.nursing_considerations,
                },
                "citations": [c.model_dump() for c in dosage.citations],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Lab values
        for lab in output.lab_values:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "lab_value",
                "tier": "source",
                "high_yield": False,
                "payload": {
                    "test": lab.test,
                    "normal_range": lab.normal_range,
                    "unit": lab.unit,
                    "significance": lab.significance,
                },
                "citations": [c.model_dump() for c in lab.citations],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Red flags
        for flag in output.red_flags:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "red_flag",
                "tier": "source",
                "high_yield": False,
                "payload": {
                    "sign_or_symptom": flag.sign_or_symptom,
                    "why_it_matters": flag.why_it_matters,
                    "action": flag.action,
                },
                "citations": [c.model_dump() for c in flag.citations],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Mnemonics
        for mnemonic in output.mnemonics:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "mnemonic",
                "tier": mnemonic.tier,
                "high_yield": False,
                "payload": {
                    "mnemonic": mnemonic.mnemonic,
                    "expansion": mnemonic.expansion,
                },
                "citations": [c.model_dump() for c in mnemonic.citations],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Intuition
        for intuition in output.intuition:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "intuition",
                "tier": "intuition",
                "high_yield": False,
                "payload": {
                    "title": intuition.title,
                    "story": intuition.story,
                    "relates_to_item_hint": intuition.relates_to_item_hint,
                },
                "citations": [],
                "ordinal": ordinal,
            }
            items.append(item)
        
        # Suggested questions
        for question in output.suggested_questions:
            ordinal += 1
            item = {
                "document_id": document_id,
                "section_id": section_id,
                "kind": "suggested_question",
                "tier": "derived",
                "high_yield": False,
                "payload": {
                    "question": question,
                },
                "citations": [],
                "ordinal": ordinal,
            }
            items.append(item)
        
        return items
    
    async def verify_items(
        self,
        items: list[dict[str, Any]],
        pages: dict[int, str],
    ) -> list[dict[str, Any]]:
        """Verify synthesized items.
        
        Args:
            items: List of items to verify
            pages: Page text dictionary
            
        Returns:
            List of verified items
        """
        verified_items = []
        
        for item in items:
            # Get page texts for this item
            item_pages = {
                p["pdf_index"]: p["text"]
                for p in pages.values()
            }
            
            # Verify the item
            result = verify_item(
                item_type=item["kind"],
                item_data=item["payload"],
                citations=item["citations"],
                pages=item_pages,
            )
            
            # Update item with verification result
            item["verification_status"] = result.status
            item["verification_detail"] = result.details
            
            # Skip failed items
            if result.status == "failed":
                continue
            
            # Add to verified items
            verified_items.append(item)
        
        return verified_items