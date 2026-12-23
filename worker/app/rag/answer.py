"""Answer generation module for RAG Q&A.

Generates grounded answers from retrieved chunks using Gemini or Groq.
"""
from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

from app.db import Database
from app.synth.prompts import build_rag_prompt

logger = logging.getLogger(__name__)


async def generate_answer(
    document_id: str,
    question: str,
    conversation_id: str | None = None,
    user_id: str | None = None,
) -> dict[str, Any]:
    """Generate a grounded answer to a question.
    
    Args:
        document_id: Document ID
        question: User's question
        conversation_id: Optional conversation ID for history
        user_id: User ID for logging
        
    Returns:
        Answer with bullets or not_found flag
    """
    # Retrieve relevant chunks
    from app.rag.retrieve import retrieve_chunks
    
    chunks = retrieve_chunks(document_id, question)
    
    if not chunks:
        # No chunks found
        return {
            "not_found": True,
            "bullets": [],
            "reason": "No relevant information found in document",
        }
    
    # Get chunk texts and page numbers
    context_chunks = [chunk["content"] for chunk in chunks]
    page_numbers = [chunk.get("page_start", 1) for chunk in chunks]
    
    # Build prompt
    prompt = build_rag_prompt(question, context_chunks, page_numbers)
    
    # Call LLM
    answer = await call_llm_for_answer(prompt)
    
    # If answer says not found, return that
    if answer.get("not_found", False):
        return {
            "not_found": True,
            "bullets": [],
            "reason": "No relevant information found in document",
        }
    
    # Extract bullets
    bullets = answer.get("bullets", [])
    
    # Verify each bullet (quote exists on cited page)
    verified_bullets = []
    dropped_count = 0
    
    for bullet in bullets:
        text = bullet.get("text", "")
        page_pdf = bullet.get("page_pdf", 0)
        quote = bullet.get("quote", "")
        
        # Verify quote exists on the page
        if verify_quote(quote, page_pdf, chunks):
            verified_bullets.append(bullet)
        else:
            dropped_count += 1
            logger.warning(f"Dropped bullet: quote not verified on page {page_pdf}")
    
    # If all bullets were dropped, return not found
    if not verified_bullets:
        return {
            "not_found": True,
            "bullets": [],
            "reason": "No verified information found in document",
        }
    
    # Log to conversation if provided
    if conversation_id and user_id:
        log_message(
            conversation_id=conversation_id,
            role="assistant",
            content={
                "bullets": verified_bullets,
                "not_found": False,
                "dropped_count": dropped_count,
            },
        )
    
    return {
        "not_found": False,
        "bullets": verified_bullets,
        "dropped_count": dropped_count,
    }


def verify_quote(
    quote: str,
    page_pdf: int,
    chunks: list[dict[str, Any]],
) -> bool:
    """Verify that a quote exists in the chunks on the specified page.
    
    Args:
        quote: Quote to verify
        page_pdf: Page number
        chunks: Retrieved chunks
        
    Returns:
        True if quote verified, False otherwise
    """
    if not quote.strip():
        return False
    
    quote_lower = quote.lower()
    
    # Find chunks that contain this page
    for chunk in chunks:
        chunk_page_start = chunk.get("page_start", 0)
        chunk_page_end = chunk.get("page_end", 0)
        
        # Check if this chunk covers the page
        if chunk_page_start <= page_pdf <= chunk_page_end:
            chunk_text = chunk.get("content", "")
            chunk_text_lower = chunk_text.lower()
            
            if quote_lower in chunk_text_lower:
                return True
    
    return False


async def call_llm_for_answer(prompt: str) -> dict[str, Any]:
    """Call LLM to generate answer from prompt.
    
    Uses Gemini as primary, Groq as fallback.
    
    Args:
        prompt: Complete prompt for the LLM
        
    Returns:
        LLM response with bullets or not_found flag
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")
    
    model = os.environ.get("GEMINI_MODEL_FAST", "gemini-3.5-flash-lite")
    
    from google import genai
    
    try:
        client = genai.Client(api_key=api_key)
        
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
                "response_schema": {
                    "type": "object",
                    "properties": {
                        "not_found": {"type": "boolean"},
                        "bullets": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "text": {"type": "string"},
                                    "page_pdf": {"type": "integer"},
                                    "quote": {"type": "string"},
                                },
                                "required": ["text", "page_pdf", "quote"],
                            },
                        },
                    },
                    "required": ["not_found", "bullets"],
                },
            },
        )
        
        import json
        
        if response.parsed:
            return response.parsed
        else:
            return json.loads(response.text)
            
    except Exception as gemini_error:
        logger.warning(f"Gemini failed, trying Groq: {gemini_error}")
        return await call_groq_for_answer(prompt)


async def call_groq_for_answer(prompt: str) -> dict[str, Any]:
    """Call Groq as fallback.
    
    Args:
        prompt: Complete prompt for the LLM
        
    Returns:
        LLM response with bullets or not_found flag
    """
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("GROQ_API_KEY not set")
    
    model = os.environ.get("GROQ_MODEL", "openai/gpt-oss-20b")
    
    from groq import Groq
    
    client = Groq(api_key=api_key)
    
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Return JSON only. No markdown formatting."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
    )
    
    import json
    
    content = response.choices[0].message.content or "{}"
    
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        logger.error(f"Failed to parse Groq response: {content}")
        return {"not_found": True, "bullets": []}


def log_message(
    conversation_id: str,
    role: str,
    content: dict[str, Any],
) -> None:
    """Log a message to the conversation.
    
    Args:
        conversation_id: Conversation ID
        role: Message role (user or assistant)
        content: Message content
    """
    supabase = Database.get_client()
    
    supabase.table("messages").insert({
        "conversation_id": conversation_id,
        "role": role,
        "content": content,
    }).execute()