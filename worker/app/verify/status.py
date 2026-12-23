"""Item verification status calculation.

This module determines the overall verification status for dashboard items
based on quote verification, numeric fidelity, and intuition rules.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from app.verify.quotes import (
    QuoteVerificationResult,
    get_verification_status,
    verify_citation,
    verify_citations,
)
from app.verify.numbers import (
    NumericVerificationResult,
    verify_dosage_numeric_fidelity,
    verify_lab_value_numeric_fidelity,
    verify_table_numeric_fidelity,
)
from app.verify.intuition import (
    IntuitionVerificationResult,
    verify_intuition,
)

logger = logging.getLogger(__name__)


@dataclass
class ItemVerificationResult:
    """Complete verification result for an item."""
    item_type: str
    item_data: dict[str, Any]
    status: str  # 'verified', 'partial', 'failed', 'not_applicable'
    quotes_passed: int
    quotes_total: int
    numeric_passed: bool
    intuition_valid: bool
    issues: list[str]
    details: dict[str, Any]


def verify_item(
    item_type: str,
    item_data: dict[str, Any],
    citations: list[dict[str, Any]],
    pages: dict[int, str],
    section_items: list[dict[str, Any]] | None = None,
) -> ItemVerificationResult:
    """Verify a dashboard item.
    
    Args:
        item_type: Type of item (key_point, table, dosage, lab_value, etc.)
        item_data: Item data
        citations: List of citations for this item
        pages: Page text dictionary
        section_items: Items from the same section (for intuition checking)
        
    Returns:
        ItemVerificationResult
    """
    issues = []
    
    # Handle intuition items specially
    if item_type == "intuition":
        title = item_data.get("title", "")
        story = item_data.get("story", "")
        
        # Check intuition rules
        intuition_result = verify_intuition(title, story, section_items)
        
        if not intuition_result.valid:
            issues.extend(intuition_result.issues)
        
        # Intuition items are always 'not_applicable' for quote verification
        # since they don't have citations
        return ItemVerificationResult(
            item_type=item_type,
            item_data=item_data,
            status="not_applicable" if intuition_result.valid else "failed",
            quotes_passed=0,
            quotes_total=0,
            numeric_passed=True,  # N/A for intuition
            intuition_valid=intuition_result.valid,
            issues=issues,
            details={"intuition_issues": intuition_result.issues},
        )
    
    # Handle other item types
    
    # 1. Verify quotes
    if not citations:
        return ItemVerificationResult(
            item_type=item_type,
            item_data=item_data,
            status="failed",
            quotes_passed=0,
            quotes_total=0,
            numeric_passed=False,
            intuition_valid=True,
            issues=["No citations provided"],
            details={"quote_verification": "No citations"},
        )
    
    quote_results = verify_citations(citations, pages)
    quotes_passed = sum(1 for r in quote_results if r.found)
    quotes_total = len(quote_results)
    
    # 2. Verify numeric fidelity for clinical items
    numeric_passed = True
    numeric_issues = []
    
    if item_type in ("dosage", "lab_value", "table"):
        if item_type == "dosage":
            numeric_result = verify_dosage_numeric_fidelity(
                item_data, citations[0].get("quote", "")
            )
            numeric_passed = numeric_result["passed"]
            numeric_issues = []
            if not numeric_result.get("missing_dose_tokens"):
                numeric_issues.append("Dose tokens verified")
            if not numeric_result.get("missing_max_tokens"):
                numeric_issues.append("Max dose tokens verified")
        elif item_type == "lab_value":
            numeric_result = verify_lab_value_numeric_fidelity(
                item_data, citations[0].get("quote", "")
            )
            numeric_passed = numeric_result["passed"]
            numeric_issues = []
            if not numeric_result.get("missing_tokens"):
                numeric_issues.append("Range tokens verified")
        elif item_type == "table":
            numeric_result = verify_table_numeric_fidelity(
                item_data, citations, pages
            )
            numeric_passed = numeric_result.get("passed", False)
            numeric_issues = numeric_result.get("details", [])
    
    # 3. Determine overall status
    if not numeric_passed:
        status = "failed"
        issues.extend(numeric_issues or ["Numeric values not found in quote"])
    elif quotes_passed < quotes_total:
        status = "partial"
        issues.append(f"{quotes_total - quotes_passed} quote(s) failed verification")
    elif quotes_passed == quotes_total:
        status = "verified"
    else:
        status = "failed"
        issues.append("All quotes failed verification")
    
    # Compile details
    details = {
        "quote_verification": [r.__dict__ for r in quote_results],
        "numeric_verification": {
            "passed": numeric_passed,
            "issues": numeric_issues,
        },
    }
    
    if item_type == "table":
        details["table_verification"] = numeric_result
    
    return ItemVerificationResult(
        item_type=item_type,
        item_data=item_data,
        status=status,
        quotes_passed=quotes_passed,
        quotes_total=quotes_total,
        numeric_passed=numeric_passed,
        intuition_valid=True,  # N/A for non-intuition items
        issues=issues,
        details=details,
    )


def determine_item_status(
    quote_results: list[QuoteVerificationResult],
    numeric_passed: bool,
) -> str:
    """Determine overall item status from verification results.
    
    Args:
        quote_results: List of quote verification results
        numeric_passed: Whether numeric fidelity check passed
        
    Returns:
        Status string: 'verified', 'partial', 'failed', or 'not_applicable'
    """
    if not numeric_passed:
        return "failed"
    
    passed = sum(1 for r in quote_results if r.found)
    total = len(quote_results)
    
    if total == 0:
        return "pending"
    elif passed == total:
        return "verified"
    elif passed == 0:
        return "failed"
    else:
        return "partial"


def filter_items_by_status(
    items: list[dict[str, Any]],
    results: list[ItemVerificationResult],
    status: str | None = None,
) -> list[tuple[dict[str, Any], ItemVerificationResult]]:
    """Filter items by verification status.
    
    Args:
        items: List of item dicts
        results: List of verification results
        status: Status to filter by (None for all)
        
    Returns:
        List of (item, result) tuples
    """
    filtered = []
    
    for item, result in zip(items, results):
        if status is None or result.status == status:
            filtered.append((item, result))
    
    return filtered


def create_verification_summary(
    results: list[ItemVerificationResult],
) -> dict[str, Any]:
    """Create a summary of verification results.
    
    Args:
        results: List of verification results
        
    Returns:
        Summary dict with counts and percentages
    """
    if not results:
        return {
            "total": 0,
            "verified": 0,
            "partial": 0,
            "failed": 0,
            "not_applicable": 0,
            "verified_pct": 0.0,
        }
    
    verified = sum(1 for r in results if r.status == "verified")
    partial = sum(1 for r in results if r.status == "partial")
    failed = sum(1 for r in results if r.status == "failed")
    not_applicable = sum(1 for r in results if r.status == "not_applicable")
    
    total = len(results)
    
    return {
        "total": total,
        "verified": verified,
        "partial": partial,
        "failed": failed,
        "not_applicable": not_applicable,
        "verified_pct": round(100.0 * verified / total, 1) if total > 0 else 0.0,
        "pass_rate_pct": round(100.0 * (verified + not_applicable) / total, 1) if total > 0 else 0.0,
    }