"""Verification layer for NurseDeck.

This package contains all verification functionality for clinical facts.
The verification layer ensures that all clinical facts shown in the dashboard
have been mechanically verified against the source PDF.

Key modules:
- normalize: Text normalization utilities
- quotes: Quote verification
- numbers: Numeric fidelity verification
- intuition: Intuition item verification
- status: Overall verification status calculation
"""
from app.verify.normalize import normalize, normalize_quote, normalize_page_text
from app.verify.quotes import verify_quote, verify_citation, QuoteVerificationResult
from app.verify.numbers import (
    extract_numeric_tokens,
    verify_numeric_fidelity,
    NumericVerificationResult,
)
from app.verify.intuition import verify_intuition, check_intuition_rules
from app.verify.status import (
    verify_item,
    determine_item_status,
    filter_items_by_status,
    create_verification_summary,
    ItemVerificationResult,
)

__all__ = [
    # normalize
    "normalize",
    "normalize_quote",
    "normalize_page_text",
    # quotes
    "verify_quote",
    "verify_citation",
    "QuoteVerificationResult",
    # numbers
    "extract_numeric_tokens",
    "verify_numeric_fidelity",
    "NumericVerificationResult",
    # intuition
    "verify_intuition",
    "check_intuition_rules",
    # status
    "verify_item",
    "determine_item_status",
    "filter_items_by_status",
    "create_verification_summary",
    "ItemVerificationResult",
]