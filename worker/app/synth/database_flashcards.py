"""Flashcard generation from database items.

Generates flashcards and quizzes from verified items stored in the database.
"""
from __future__ import annotations

import logging
from typing import Any

from app.db import Database
from app.synth.prompts import build_flashcard_prompt

logger = logging.getLogger(__name__)


def generate_flashcards_from_db(
    document_id: str,
    user_id: str,
) -> list[dict[str, Any]]:
    """Generate flashcards from verified items in the database.
    
    Args:
        document_id: Document ID
        user_id: User ID
        
    Returns:
        List of flashcard dicts
    """
    # Get verified items from database
    supabase = Database.get_client()
    
    result = supabase.table("items").select("*").eq("document_id", document_id).eq("verification_status", "verified").execute()
    items = result.data or []
    
    flashcards = []
    
    for item in items:
        # Only generate flashcards for certain item types
        if item["kind"] not in ("key_point", "dosage", "lab_value", "red_flag", "mnemonic"):
            continue
        
        # Generate front and back
        front, back = build_flashcard_prompt(item["kind"], item["payload"])
        
        # Get page number from payload or citations
        page_pdf = None
        if item["payload"].get("page_start"):
            page_pdf = item["payload"]["page_start"]
        elif item["citations"] and len(item["citations"]) > 0:
            page_pdf = item["citations"][0].get("page_pdf")
        
        # Create flashcard
        flashcard = {
            "document_id": document_id,
            "item_id": item["id"],
            "user_id": user_id,
            "front": front,
            "back": back,
            "page_pdf": page_pdf,
            "due_at": None,  # First due time will be set by SRS algorithm
            "interval_days": 0,
        }
        
        flashcards.append(flashcard)
    
    return flashcards


def generate_quick_quiz_from_db(
    document_id: str,
    user_id: str,
    num_questions: int = 5,
) -> list[dict[str, Any]]:
    """Generate a quick quiz from verified items in the database.
    
    Args:
        document_id: Document ID
        user_id: User ID
        num_questions: Number of questions to generate
        
    Returns:
        List of quiz question dicts
    """
    # Get verified items from database
    supabase = Database.get_client()
    
    result = supabase.table("items").select("*").eq("document_id", document_id).eq("verification_status", "verified").execute()
    items = result.data or []
    
    # Only use dosage and lab value items for quiz questions
    quiz_items = [
        item for item in items
        if item["kind"] in ("dosage", "lab_value")
    ]
    
    # Take first N items
    quiz_items = quiz_items[:num_questions]
    
    quizzes = []
    for i, item in enumerate(quiz_items):
        if item["kind"] == "dosage":
            drug = item["payload"].get("drug", "a drug")
            indication = item["payload"].get("indication", "a condition")
            dose = item["payload"].get("dose", "the dose")
            
            # Get all other doses for distractors (would need more logic in production)
            # For now, use a placeholder
            options = [dose, "Incorrect option 1", "Incorrect option 2", "Incorrect option 3"]
            
            quiz = {
                "document_id": document_id,
                "user_id": user_id,
                "question_type": "dosage",
                "question": f"What is the dose of {drug} for {indication}?",
                "options": options,
                "correct_answer": dose,
                "page_pdf": item["payload"].get("page_start"),
            }
        else:  # lab_value
            test = item["payload"].get("test", "a test")
            normal_range = item["payload"].get("normal_range", "normal range")
            
            options = [normal_range, "Incorrect range 1", "Incorrect range 2", "Incorrect range 3"]
            
            quiz = {
                "document_id": document_id,
                "user_id": user_id,
                "question_type": "lab_value",
                "question": f"What is the normal range for {test}?",
                "options": options,
                "correct_answer": normal_range,
                "page_pdf": item["payload"].get("page_start"),
            }
        
        quizzes.append(quiz)
    
    return quizzes