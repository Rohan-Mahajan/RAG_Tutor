"""Embedding generation using Gemini embedding models."""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from google import genai
from google.genai import types

from app.llm.ratelimit import RateLimiter

logger = logging.getLogger(__name__)


async def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of texts.
    
    Args:
        texts: List of text strings to embed
        
    Returns:
        List of embedding vectors
    """
    if not texts:
        return []
    
    # Get embedding dimension from environment
    embed_dim = int(os.environ.get("EMBED_DIM", "768"))
    
    # Initialize Gemini client
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY not set")
        return [[] for _ in texts]
    
    client = genai.Client(api_key=api_key)
    
    # Batch texts (Gemini supports up to 2048 tokens per input for embedding-001,
    # 8192 for embedding-2. We'll batch conservatively.)
    batch_size = 16
    all_embeddings: list[list[float]] = []
    
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]
        
        try:
            # Generate embeddings
            response = client.models.embed_content(
                model=os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-2"),
                contents=batch,
                config=types.EmbedContentConfig(
                    output_dimensionality=embed_dim,
                    task_type="RETRIEVAL_DOCUMENT",
                ),
            )
            
            # Extract embedding vectors
            for embedding in response.embeddings:
                all_embeddings.append(embedding.values)
            
            # Log token usage (estimate: ~1.3 tokens per word)
            total_words = sum(len(text.split()) for text in batch)
            estimated_tokens = int(total_words * 1.3)
            RateLimiter().log_usage("gemini-embedding", estimated_tokens, 0)
            
            logger.debug(f"Generated embeddings for batch {i//batch_size + 1}")
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings for batch starting at index {i}: {e}")
            # Add empty embeddings for failed batch
            all_embeddings.extend([[] for _ in batch])
            
            # If it's a rate limit error, wait and retry
            if "429" in str(e) or "rate limit" in str(e).lower():
                logger.warning("Rate limited, waiting 60 seconds")
                await asyncio.sleep(60)
                # Try one more time
                try:
                    response = client.models.embed_content(
                        model=os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-2"),
                        contents=batch,
                        config=types.EmbedContentConfig(
                            output_dimensionality=embed_dim,
                            task_type="RETRIEVAL_DOCUMENT",
                        ),
                    )
                    
                    for embedding in response.embeddings:
                        all_embeddings[-len(batch):] = [embedding.values]
                    
                    logger.info("Successfully retried after rate limit")
                except Exception as retry_e:
                    logger.error(f"Retry also failed: {retry_e}")
    
    return all_embeddings


async def embed_query(text: str) -> list[float]:
    """Generate embedding for a query (uses RETRIEVAL_QUERY task type)."""
    if not text.strip():
        return []
    
    # Get embedding dimension from environment
    embed_dim = int(os.environ.get("EMBED_DIM", "768"))
    
    # Initialize Gemini client
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY not set")
        return []
    
    client = genai.Client(api_key=api_key)
    
    try:
        response = client.models.embed_content(
            model=os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-2"),
            contents=[text],
            config=types.EmbedContentConfig(
                output_dimensionality=embed_dim,
                task_type="RETRIEVAL_QUERY",
            ),
        )
        
        if response.embeddings:
            # Log token usage
            word_count = len(text.split())
            estimated_tokens = int(word_count * 1.3)
            RateLimiter().log_usage("gemini-embedding", estimated_tokens, 0)
            
            return response.embeddings[0].values
        else:
            return []
            
    except Exception as e:
        logger.error(f"Failed to generate query embedding: {e}")
        return []