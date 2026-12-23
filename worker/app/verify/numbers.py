"""Numeric verification for clinical facts.

This module ensures that all numerical values in clinical facts (dosages, lab values,
etc.) are present in the cited quotes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional

from app.verify.normalize import normalize_value


@dataclass
class NumericVerificationResult:
    """Result of numeric verification."""
    field: str
    expected: str
    found_in_quote: bool
    quote: str = ""
    reason: str = ""


def extract_numeric_tokens(text: str) -> list[str]:
    """Extract numeric tokens from text.
    
    Args:
        text: Text to extract numbers from
        
    Returns:
        List of numeric tokens (as strings)
    """
    if not text:
        return []
    
    # Patterns for different number formats
    patterns = [
        # Integers: 50, 100, 250
        r"\b\d+\b",
        # Decimals: 0.5, 1.5, 50.0
        r"\b\d+\.\d+\b",
        # Ranges: 0.5-1.0, 50-100, 0.5–1.0 (with en-dash)
        r"\b\d+\.\d+[-–]\d+\.\d+\b",
        r"\b\d+[-–]\d+\b",
        # Fractions: 1/2, 1/4
        r"\b\d+/\d+\b",
        # Percentages: 50%, 0.5%
        r"\b\d+\.\d+%|\b\d+%",
        # Scientific notation: 1e5, 1.5e-3
        r"\b\d+\.?\d*[eE][+-]?\d+\b",
    ]
    
    tokens = []
    for pattern in patterns:
        matches = re.findall(pattern, text)
        tokens.extend(matches)
    
    return tokens


def verify_numeric_fidelity(
    item_type: str,
    item_data: dict[str, Any],
    quote: str,
) -> NumericVerificationResult:
    """Verify that all numeric values in an item are present in the quote.
    
    Args:
        item_type: Type of item (dosage, lab_value, table, etc.)
        item_data: Item data containing the values
        quote: The citation quote
        
    Returns:
        NumericVerificationResult
    """
    # Extract numeric tokens from item
    item_tokens = extract_item_numeric_tokens(item_type, item_data)
    
    # Extract numeric tokens from quote
    quote_tokens = extract_numeric_tokens(quote)
    
    # Normalize tokens for comparison
    item_tokens_normalized = [normalize_value(t) for t in item_tokens]
    quote_tokens_normalized = [normalize_value(t) for t in quote_tokens]
    
    # Check if all item tokens are in quote
    missing_tokens = []
    for token in item_tokens_normalized:
        # Check exact match
        if token in quote_tokens_normalized:
            continue
        
        # Check if it's a substring of any quote token
        found_as_substring = False
        for quote_token in quote_tokens_normalized:
            if token in quote_token or quote_token in token:
                found_as_substring = True
                break
        
        if not found_as_substring:
            missing_tokens.append(token)
    
    if not missing_tokens:
        return NumericVerificationResult(
            field="all numeric values",
            expected=str(item_tokens),
            found_in_quote=True,
            quote=quote,
            reason="All numeric values found in quote",
        )
    
    return NumericVerificationResult(
        field="numeric values",
        expected=str(item_tokens),
        found_in_quote=False,
        quote=quote,
        reason=f"Missing tokens: {missing_tokens}",
    )


def extract_item_numeric_tokens(
    item_type: str,
    item_data: dict[str, Any],
) -> list[str]:
    """Extract numeric tokens from an item based on its type.
    
    Args:
        item_type: Type of item
        item_data: Item data
        
    Returns:
        List of numeric tokens
    """
    tokens = []
    
    if item_type in ("dosage", "dosage"):
        # Dosage items
        dose = item_data.get("dose", "")
        tokens.extend(extract_numeric_tokens(dose))
        
        max_dose = item_data.get("max_dose")
        if max_dose:
            tokens.extend(extract_numeric_tokens(max_dose))
    
    elif item_type in ("lab_value", "lab_value"):
        # Lab value items
        normal_range = item_data.get("normal_range", "")
        tokens.extend(extract_numeric_tokens(normal_range))
    
    elif item_type in ("table", "table"):
        # Table items - check all cells
        rows = item_data.get("rows", [])
        for row in rows:
            cells = row.get("cells", [])
            for cell in cells:
                tokens.extend(extract_numeric_tokens(str(cell)))
    
    elif item_type == "red_flag":
        # Red flags might have values
        why_matters = item_data.get("why_it_matters", "")
        tokens.extend(extract_numeric_tokens(why_matters))
    
    return tokens


def verify_table_numeric_fidelity(
    table_data: dict[str, Any],
    citations: list[dict[str, Any]],
    pages: dict[int, str],
) -> dict[str, Any]:
    """Verify numeric fidelity for a table.
    
    Args:
        table_data: Table item data
        citations: List of citations for the table
        pages: Page text dictionary
        
    Returns:
        Verification result dict
    """
    results = []
    
    # For tables, we verify each row against its citations
    rows = table_data.get("rows", [])
    
    if not citations or len(citations) < len(rows):
        return {
            "passed": False,
            "reason": "Insufficient citations for all rows",
            "details": [],
        }
    
    for i, row in enumerate(rows):
        if i >= len(citations):
            break
            
        citation = citations[i]
        quote = citation.get("quote", "")
        
        # Extract cell values
        cells = row.get("cells", [])
        for cell in cells:
            cell_tokens = extract_numeric_tokens(str(cell))
            quote_tokens = extract_numeric_tokens(quote)
            
            missing = []
            for token in cell_tokens:
                if token not in quote_tokens:
                    missing.append(token)
            
            if missing:
                results.append({
                    "row": i,
                    "cell": str(cell)[:50],
                    "missing_tokens": missing,
                    "quote": quote[:100],
                    "passed": False,
                })
            else:
                results.append({
                    "row": i,
                    "cell": str(cell)[:50],
                    "missing_tokens": [],
                    "quote": quote[:100],
                    "passed": True,
                })
    
    all_passed = all(r["passed"] for r in results)
    
    return {
        "passed": all_passed,
        "details": results,
    }


def verify_dosage_numeric_fidelity(
    dosage_data: dict[str, Any],
    quote: str,
) -> dict[str, Any]:
    """Verify numeric fidelity for a dosage item.
    
    Args:
        dosage_data: Dosage item data
        quote: Citation quote
        
    Returns:
        Verification result dict
    """
    dose = dosage_data.get("dose", "")
    max_dose = dosage_data.get("max_dose")
    
    dose_tokens = extract_numeric_tokens(dose)
    quote_tokens = extract_numeric_tokens(quote)
    
    missing_dose = [t for t in dose_tokens if t not in quote_tokens]
    
    max_dose_tokens = []
    missing_max = []
    if max_dose:
        max_dose_tokens = extract_numeric_tokens(max_dose)
        missing_max = [t for t in max_dose_tokens if t not in quote_tokens]
    
    all_passed = not missing_dose and not missing_max
    
    return {
        "passed": all_passed,
        "dose_tokens": dose_tokens,
        "missing_dose_tokens": missing_dose,
        "max_dose_tokens": max_dose_tokens,
        "missing_max_tokens": missing_max,
        "quote": quote[:100],
    }


def verify_lab_value_numeric_fidelity(
    lab_value_data: dict[str, Any],
    quote: str,
) -> dict[str, Any]:
    """Verify numeric fidelity for a lab value item.
    
    Args:
        lab_value_data: Lab value item data
        quote: Citation quote
        
    Returns:
        Verification result dict
    """
    normal_range = lab_value_data.get("normal_range", "")
    
    range_tokens = extract_numeric_tokens(normal_range)
    quote_tokens = extract_numeric_tokens(quote)
    
    missing = [t for t in range_tokens if t not in quote_tokens]
    
    return {
        "passed": not missing,
        "range_tokens": range_tokens,
        "missing_tokens": missing,
        "quote": quote[:100],
    }