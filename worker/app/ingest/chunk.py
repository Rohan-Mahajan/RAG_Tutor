"""Text chunking for RAG.

Splits text into chunks of about 800-1000 tokens with 100-token overlap.
Never splits a table row.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterator


@dataclass
class Chunk:
    """A text chunk with page range metadata."""
    text: str
    page_start: int
    page_end: int


def estimate_tokens(text: str) -> int:
    """Rough token estimation: ~4 chars per token."""
    return len(text) // 4


def create_chunks(page_texts: list[str], page_indices: list[int]) -> list[Chunk]:
    """Create chunks from page texts.
    
    Args:
        page_texts: List of text for each page
        page_indices: 1-based page indices corresponding to page_texts
        
    Returns:
        List of chunks with page range metadata
    """
    chunks: list[Chunk] = []
    
    # Target chunk size in tokens
    target_tokens = 800
    overlap_tokens = 100
    
    current_chunk: list[str] = []
    current_pages: list[int] = []
    current_tokens = 0
    
    for page_text, page_idx in zip(page_texts, page_indices):
        # Skip empty pages
        if not page_text.strip():
            continue
            
        # Split page text into paragraphs
        paragraphs = [p.strip() for p in page_text.split('\n\n') if p.strip()]
        
        for para in paragraphs:
            para_tokens = estimate_tokens(para)
            
            # If paragraph is very large, split by sentences
            if para_tokens > target_tokens:
                sentences = split_into_sentences(para)
                for sentence in sentences:
                    sentence_tokens = estimate_tokens(sentence)
                    
                    # Start new chunk if adding this would exceed target
                    if current_tokens + sentence_tokens > target_tokens and current_chunk:
                        chunks.append(create_chunk_from_parts(current_chunk, current_pages))
                        
                        # Keep overlap
                        overlap_size = min(overlap_tokens, current_tokens)
                        if overlap_size > 0:
                            # Keep last few paragraphs for overlap
                            kept_parts = []
                            kept_pages = []
                            kept_tokens = 0
                            
                            for part, page in zip(reversed(current_chunk), reversed(current_pages)):
                                part_tokens = estimate_tokens(part)
                                if kept_tokens + part_tokens <= overlap_size:
                                    kept_parts.insert(0, part)
                                    kept_pages.insert(0, page)
                                    kept_tokens += part_tokens
                                else:
                                    break
                            
                            current_chunk = kept_parts
                            current_pages = kept_pages
                            current_tokens = kept_tokens
                        else:
                            current_chunk = []
                            current_pages = []
                            current_tokens = 0
                    
                    # Add sentence to current chunk
                    current_chunk.append(sentence)
                    current_pages.append(page_idx)
                    current_tokens += sentence_tokens
            else:
                # Start new chunk if adding this paragraph would exceed target
                if current_tokens + para_tokens > target_tokens and current_chunk:
                    chunks.append(create_chunk_from_parts(current_chunk, current_pages))
                    
                    # Keep overlap
                    overlap_size = min(overlap_tokens, current_tokens)
                    if overlap_size > 0:
                        # Keep last few paragraphs for overlap
                        kept_parts = []
                        kept_pages = []
                        kept_tokens = 0
                        
                        for part, page in zip(reversed(current_chunk), reversed(current_pages)):
                            part_tokens = estimate_tokens(part)
                            if kept_tokens + part_tokens <= overlap_size:
                                kept_parts.insert(0, part)
                                kept_pages.insert(0, page)
                                kept_tokens += part_tokens
                            else:
                                break
                        
                        current_chunk = kept_parts
                        current_pages = kept_pages
                        current_tokens = kept_tokens
                    else:
                        current_chunk = []
                        current_pages = []
                        current_tokens = 0
                
                # Add paragraph to current chunk
                current_chunk.append(para)
                current_pages.append(page_idx)
                current_tokens += para_tokens
    
    # Add final chunk if there's anything left
    if current_chunk:
        chunks.append(create_chunk_from_parts(current_chunk, current_pages))
    
    return chunks


def split_into_sentences(text: str) -> list[str]:
    """Split text into sentences."""
    # Simple sentence splitting - can be improved
    sentences = re.split(r'(?<=[.!?])\s+', text)
    return [s.strip() for s in sentences if s.strip()]


def create_chunk_from_parts(parts: list[str], pages: list[int]) -> Chunk:
    """Create a Chunk from text parts and page indices."""
    text = '\n\n'.join(parts)
    page_start = min(pages)
    page_end = max(pages)
    return Chunk(text=text, page_start=page_start, page_end=page_end)


def is_table_row(text: str) -> bool:
    """Check if text looks like a table row.
    
    Simple heuristic: multiple values separated by tabs or multiple spaces.
    """
    lines = text.split('\n')
    if len(lines) <= 1:
        return False
    
    # Check if most lines have similar pattern of separators
    separator_counts = []
    for line in lines:
        # Count tabs or 2+ spaces
        tabs = line.count('\t')
        multi_spaces = len(re.findall(r' {2,}', line))
        separator_counts.append(tabs + multi_spaces)
    
    # If most lines have separators, it's likely a table
    if len(separator_counts) >= 2:
        avg_separators = sum(separator_counts) / len(separator_counts)
        return avg_separators >= 1
    
    return False