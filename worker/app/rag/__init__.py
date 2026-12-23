"""RAG (Retrieval-Augmented Generation) module for NurseDeck.

This package provides Q&A functionality using hybrid retrieval:
- Keyword search (Full-Text Search)
- Vector search (pgvector)
- Reciprocal Rank Fusion (RRF) to combine results

Key modules:
- retrieve: Hybrid retrieval with keyword and vector search
- answer: Answer generation with verification
"""
from app.rag.retrieve import retrieve_chunks, keyword_search, vector_search
from app.rag.answer import generate_answer

__all__ = [
    "retrieve_chunks",
    "keyword_search",
    "vector_search",
    "generate_answer",
]