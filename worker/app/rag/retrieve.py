"""Retrieval module for RAG Q&A.

Implements hybrid retrieval using keyword search (FTS) and vector search,
with Reciprocal Rank Fusion to combine results.
"""
from __future__ import annotations

import logging
import os
from typing import Any

from app.db import Database
from app.ingest.embed import embed_query

logger = logging.getLogger(__name__)

# Default minimum retrieval score threshold
DEFAULT_RETRIEVAL_MIN_SCORE = 0.1


def keyword_search(
    document_id: str,
    query: str,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """Perform full-text search on document chunks.
    
    Args:
        document_id: Document ID to search within
        query: Search query
        top_k: Number of results to return
        
    Returns:
        List of matching chunks
    """
    # Use raw SQL for FTS search
    query_sql = """
        SELECT id, content, page_start, page_end, 
               ts_rank(tsv, websearch_to_tsquery('english', %s)) as rank
        FROM chunks
        WHERE document_id = %s
        AND tsv @@ websearch_to_tsquery('english', %s)
        ORDER BY rank DESC
        LIMIT %s
    """
    
    try:
        supabase = Database.get_client()
        
        # Use rpc to execute custom SQL
        result = supabase.rpc("execute_sql", {
            "sql": query_sql,
            "params": [query, document_id, query, top_k]
        }).execute()
        
        return result.data or []
        
    except Exception as e:
        logger.error(f"Keyword search failed: {e}")
        return []


def vector_search(
    document_id: str,
    query: str,
    top_k: int = 20,
    min_score: float = DEFAULT_RETRIEVAL_MIN_SCORE,
) -> list[dict[str, Any]]:
    """Perform vector similarity search on document chunks.
    
    Args:
        document_id: Document ID to search within
        query: Search query
        top_k: Number of results to return
        min_score: Minimum cosine similarity score
        
    Returns:
        List of matching chunks with similarity scores
    """
    # Embed the query
    query_embedding = embed_query(query)
    
    if not query_embedding:
        logger.warning("Failed to embed query")
        return []
    
    # Get embedding dimension from environment
    embed_dim = int(os.environ.get("EMBED_DIM", "768"))
    
    try:
        supabase = Database.get_client()
        
        # Build the query with vector similarity
        # Note: This requires pgvector to be installed and the embedding column to be of type vector(768)
        query_sql = f"""
            SELECT id, content, page_start, page_end,
                   1 - (embedding <-> %s::vector({embed_dim})) as similarity
            FROM chunks
            WHERE document_id = %s
            ORDER BY similarity DESC
            LIMIT %s
        """
        
        result = supabase.rpc("execute_sql", {
            "sql": query_sql,
            "params": [query_embedding, document_id, top_k]
        }).execute()
        
        return result.data or []
        
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        return []


def reciprocal_rank_fusion(
    keyword_results: list[dict[str, Any]],
    vector_results: list[dict[str, Any]],
    k: int = 60,
) -> list[dict[str, Any]]:
    """Combine results using Reciprocal Rank Fusion.
    
    RRF scores each item based on its rank in both result lists.
    Items that appear in both lists get boosted scores.
    
    Args:
        keyword_results: Keyword search results
        vector_results: Vector search results
        k: RRF parameter (default 60)
        
    Returns:
        Combined and sorted results
    """
    # Create rank dictionaries
    keyword_ranks = {item["id"]: rank + 1 for rank, item in enumerate(keyword_results)}
    vector_ranks = {item["id"]: rank + 1 for rank, item in enumerate(vector_results)}
    
    # Collect all unique item IDs
    all_ids = set(keyword_ranks.keys()) | set(vector_ranks.keys())
    
    # Calculate RRF scores
    rrf_scores = {}
    for item_id in all_ids:
        keyword_rank = keyword_ranks.get(item_id, float("inf"))
        vector_rank = vector_ranks.get(item_id, float("inf"))
        
        # RRF score = sum of 1/(rank + k) for each list
        score = 1 / (keyword_rank + k) + 1 / (vector_rank + k)
        rrf_scores[item_id] = score
    
    # Sort by score descending
    sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
    
    # Build combined results
    results = []
    for item_id in sorted_ids:
        # Prefer keyword result, fall back to vector
        item = next(
            (item for item in keyword_results if item["id"] == item_id),
            next((item for item in vector_results if item["id"] == item_id), None)
        )
        
        if item:
            item["rrf_score"] = rrf_scores[item_id]
            results.append(item)
    
    return results


def retrieve_chunks(
    document_id: str,
    question: str,
    top_k: int = 6,
    keyword_top_k: int = 20,
    vector_top_k: int = 20,
) -> list[dict[str, Any]]:
    """Retrieve relevant chunks for a question.
    
    Args:
        document_id: Document ID
        question: User's question
        top_k: Final number of chunks to return
        keyword_top_k: Keyword search results
        vector_top_k: Vector search results
        
    Returns:
        List of top relevant chunks
    """
    # Perform both searches
    keyword_results = keyword_search(document_id, question, keyword_top_k)
    vector_results = vector_search(document_id, question, vector_top_k)
    
    # Combine with RRF
    combined = reciprocal_rank_fusion(keyword_results, vector_results)
    
    # Take top K
    top_chunks = combined[:top_k]
    
    logger.info(f"Retrieved {len(top_chunks)} chunks for question")
    
    return top_chunks


def boost_exact_matches(
    chunks: list[dict[str, Any]],
    query: str,
) -> list[dict[str, Any]]:
    """Boost chunks that contain exact query matches.
    
    Args:
        chunks: List of chunks
        query: Search query
        
    Returns:
        Boosted chunks (same order if no boosts needed)
    """
    query_lower = query.lower()
    
    # Simple implementation: if a chunk contains the exact query,
    # it should already rank highly in keyword search
    
    # For more sophisticated boosting, we could:
    # 1. Add a bonus score to chunks containing exact query
    # 2. Re-sort based on boosted scores
    # 3. Move exact matches to the top
    
    return chunks