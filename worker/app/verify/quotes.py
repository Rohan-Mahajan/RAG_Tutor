"""Quote verification for clinical facts.

This module provides functions to verify that citations (quotes with page numbers)
exist in the source PDF text.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Optional

from rapidfuzz import fuzz

from app.verify.normalize import normalize_page_text, normalize_quote

logger = logging.getLogger(__name__)

# Default threshold for fuzzy matching (0-100)
DEFAULT_QUOTE_MATCH_THRESHOLD = 92


@dataclass
class QuoteVerificationResult:
    """Result of quote verification."""
    quote: str
    page_pdf: int
    found: bool
    score: float = 0.0
    corrected_page: Optional[int] = None
    exact_match: bool = False
    reason: str = ""


def verify_quote(
    quote: str,
    page_pdf: int,
    pages: dict[int, str],  # pdf_index -> page text
    threshold: float = DEFAULT_QUOTE_MATCH_THRESHOLD,
) -> QuoteVerificationResult:
    """Verify that a quote exists on a specific page.
    
    Args:
        quote: The quote to verify
        page_pdf: The PDF page index (1-based)
        pages: Dictionary mapping page indices to page text
        threshold: Fuzzy match threshold (0-100)
        
    Returns:
        QuoteVerificationResult with verification details
    """
    if not quote.strip():
        return QuoteVerificationResult(
            quote=quote,
            page_pdf=page_pdf,
            found=False,
            reason="Empty quote",
        )
    
    # Normalize the quote
    normalized_quote = normalize_quote(quote)
    
    # Check if page exists
    if page_pdf not in pages:
        # Try neighbor pages (±1) in case of page-split text
        for neighbor in [page_pdf - 1, page_pdf + 1]:
            if neighbor in pages:
                result = _verify_quote_on_page(
                    normalized_quote, pages[neighbor], neighbor, threshold
                )
                if result.found:
                    result.corrected_page = neighbor
                    return result
        
        return QuoteVerificationResult(
            quote=quote,
            page_pdf=page_pdf,
            found=False,
            reason=f"Page {page_pdf} not found",
        )
    
    # Verify on the specified page
    result = _verify_quote_on_page(
        normalized_quote, pages[page_pdf], page_pdf, threshold
    )
    
    return result


def _verify_quote_on_page(
    normalized_quote: str,
    page_text: str,
    page_pdf: int,
    threshold: float,
) -> QuoteVerificationResult:
    """Verify quote on a specific page text.
    
    Args:
        normalized_quote: Normalized quote to find
        page_text: Page text to search in
        page_pdf: Page index
        threshold: Fuzzy match threshold
        
    Returns:
        QuoteVerificationResult
    """
    # Normalize page text
    normalized_page = normalize_page_text(page_text)
    
    # Check for exact substring match first
    if normalized_quote in normalized_page:
        return QuoteVerificationResult(
            quote=normalized_quote,
            page_pdf=page_pdf,
            found=True,
            score=100.0,
            exact_match=True,
            reason="Exact substring match",
        )
    
    # Try fuzzy matching
    score = fuzz.partial_ratio(normalized_quote, normalized_page)
    
    if score >= threshold:
        return QuoteVerificationResult(
            quote=normalized_quote,
            page_pdf=page_pdf,
            found=True,
            score=score,
            exact_match=False,
            reason=f"Fuzzy match (score={score})",
        )
    
    return QuoteVerificationResult(
        quote=normalized_quote,
        page_pdf=page_pdf,
        found=False,
        score=score,
        reason=f"Below threshold (score={score}, threshold={threshold})",
    )


def verify_citation(
    citation: dict[str, Any],
    pages: dict[int, str],
    threshold: float = DEFAULT_QUOTE_MATCH_THRESHOLD,
) -> QuoteVerificationResult:
    """Verify a citation dictionary.
    
    Args:
        citation: Dict with 'quote' and 'page_pdf' keys
        pages: Dictionary mapping page indices to page text
        threshold: Fuzzy match threshold
        
    Returns:
        QuoteVerificationResult
    """
    quote = citation.get("quote", "")
    page_pdf = citation.get("page_pdf")
    
    if not page_pdf:
        return QuoteVerificationResult(
            quote=quote,
            page_pdf=0,
            found=False,
            reason="Missing page_pdf",
        )
    
    return verify_quote(quote, page_pdf, pages, threshold)


def verify_citations(
    citations: list[dict[str, Any]],
    pages: dict[int, str],
    threshold: float = DEFAULT_QUOTE_MATCH_THRESHOLD,
) -> list[QuoteVerificationResult]:
    """Verify multiple citations.
    
    Args:
        citations: List of citation dicts
        pages: Dictionary mapping page indices to page text
        threshold: Fuzzy match threshold
        
    Returns:
        List of verification results
    """
    return [
        verify_citation(citation, pages, threshold)
        for citation in citations
    ]


def find_quote_in_page(
    quote: str,
    page_text: str,
    threshold: float = DEFAULT_QUOTE_MATCH_THRESHOLD,
) -> Optional[tuple[str, int, int]]:
    """Find a quote in page text and return the matched text and position.
    
    Args:
        quote: Quote to find
        page_text: Page text to search in
        threshold: Fuzzy match threshold
        
    Returns:
        Tuple of (matched_text, start_pos, end_pos) or None if not found
    """
    normalized_quote = normalize_quote(quote)
    normalized_page = normalize_page_text(page_text)
    
    # Try exact match first
    if normalized_quote in normalized_page:
        # Find position in normalized text
        start = normalized_page.index(normalized_quote)
        end = start + len(normalized_quote)
        
        # Map back to original text (this is approximate)
        return quote, start, end
    
    # Try fuzzy match
    score, start, end = _fuzzy_find(normalized_quote, normalized_page, threshold)
    
    if score >= threshold:
        return quote, start, end
    
    return None


def _fuzzy_find(
    query: str,
    text: str,
    threshold: float,
) -> tuple[float, int, int]:
    """Find query in text using fuzzy matching.
    
    Returns:
        Tuple of (best_score, start_pos, end_pos)
    """
    best_score = 0.0
    best_start = 0
    best_end = 0
    
    query_len = len(query)
    
    # Sliding window search
    window_size = max(query_len, 20)
    
    for i in range(len(text) - window_size + 1):
        window = text[i:i + window_size]
        score = fuzz.partial_ratio(query, window)
        
        if score > best_score:
            best_score = score
            best_start = i
            best_end = i + window_size
            
            if score >= threshold:
                # Found a good match, can stop early
                break
    
    return best_score, best_start, best_end


def get_verification_status(
    results: list[QuoteVerificationResult],
    citation_count: int,
) -> str:
    """Determine overall verification status from quote results.
    
    Args:
        results: List of quote verification results
        citation_count: Total number of expected citations
        
    Returns:
        Verification status string
    """
    if not results:
        return "pending"
    
    passed = sum(1 for r in results if r.found)
    failed = sum(1 for r in results if not r.found)
    
    if failed == 0:
        return "verified"
    elif passed == 0:
        return "failed"
    else:
        return "partial"