"""Synthesis engine for NurseDeck.

This package contains the section synthesis and verification functionality.
It uses Gemini's structured output to extract clinical facts from PDF sections.

Key modules:
- schemas: Pydantic schemas for synthesis output
- prompts: Synthesis and RAG prompts
- runner: Section synthesis runner
- flashcards: Flashcard generation
"""
from app.synth.schemas import SynthesisOutput, KeyPoint, DosageItem
from app.synth.prompts import build_synthesis_prompt, build_rag_prompt
from app.synth.runner import SynthesisRunner
from app.synth.flashcards import generate_flashcards_from_items

__all__ = [
    "SynthesisOutput",
    "KeyPoint",
    "DosageItem",
    "build_synthesis_prompt",
    "build_rag_prompt",
    "SynthesisRunner",
    "generate_flashcards_from_items",
]