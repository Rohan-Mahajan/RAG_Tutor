"""Normalization utilities for verification.

This module provides text normalization functions used throughout the verification
layer to ensure consistent comparison of quotes and values.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional


def normalize(s: str) -> str:
    """Normalize text for comparison.
    
    Performs the following transformations:
    - Lowercase
    - Unify unicode (NFKC normalization)
    - Replace smart quotes/dashes with ASCII equivalents
    - Remove hyphenation line breaks ("treat-\nment" -> "treatment")
    - Collapse whitespace
    - Strip spaces around punctuation
    
    Args:
        s: Input text to normalize
        
    Returns:
        Normalized text
    """
    if not s:
        return ""
    
    # NFKC normalization - composite characters to base + combining marks
    s = unicodedata.normalize("NFKC", s)
    
    # Replace smart quotes with ASCII equivalents
    s = s.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    
    # Replace smart dashes with ASCII equivalents
    s = s.replace("–", "-").replace("—", "-").replace("−", "-")
    
    # Replace ellipsis with three dots
    s = s.replace("…", "...")
    
    # Remove hyphenation line breaks ("treat-\nment" -> "treatment")
    # Match word + hyphen + newline + word continuation
    s = re.sub(r"(\w)-\n(\w)", r"\1\2", s)
    
    # Also handle non-word hyphenation
    s = re.sub(r"([^\s])-?\n([^\s])", r"\1\2", s)
    
    # Replace multiple spaces with single space
    s = re.sub(r"\s+", " ", s)
    
    # Strip spaces around punctuation
    s = re.sub(r"\s+([.,;:!?])", r"\1", s)
    s = re.sub(r"([.,;:!?])\s+", r"\1", s)
    
    # Strip leading/trailing whitespace
    s = s.strip()
    
    # Lowercase for comparison
    s = s.lower()
    
    return s


def normalize_quote(quote: str) -> str:
    """Normalize a quote specifically for matching against page text.
    
    Args:
        quote: Quote to normalize
        
    Returns:
        Normalized quote
    """
    return normalize(quote)


def normalize_page_text(text: str) -> str:
    """Normalize page text for comparison with quotes.
    
    Args:
        text: Page text to normalize
        
    Returns:
        Normalized page text
    """
    return normalize(text)


def normalize_value(value: str) -> str:
    """Normalize a numerical or clinical value for comparison.
    
    Args:
        value: Value to normalize
        
    Returns:
        Normalized value
    """
    s = normalize(value)
    
    # Handle common variations in values
    # Replace different dash types with hyphen
    s = re.sub(r"[–—−]", "-", s)
    
    # Standardize decimal formatting
    # Handle spaces around decimal point
    s = re.sub(r"(\d)\s+\.\s+(\d)", r"\1.\2", s)
    
    # Handle percentage formatting
    s = re.sub(r"(\d+)\s*%\s*", r"\1%", s)
    
    return s


def strip_units(text: str) -> str:
    """Strip common clinical units from text for comparison.
    
    Args:
        text: Text that may contain units
        
    Returns:
        Text with units stripped
    """
    # Common clinical units
    units = [
        r"\s*mg\b", r"\s*mcg\b", r"\s*mL\b", r"\s*L\b",
        r"\s*g\b", r"\s* IU\b", r"\s*UI\b",
        r"\s*mmol\b", r"\s*mEq\b", r"\s*mmHg\b",
        r"\s*units\b", r"\s*units/\s*L\b",
        r"\s*cells/\s*mL\b", r"\s*cells/\s*µL\b",
        r"\s*cells/\s*µL\b", r"\s*cells/\s*µl\b",
        r"\s*cells/\s*L\b",
        r"\s*cells/\s*L\b", r"\s*cells/\s*ul\b",
        r"\s*cells/\s*ul\b", r"\s*cells/\s*L\b",
        r"\s*/\s*dL\b", r"\s*/\s*L\b",
        r"\s*cells\b", r"\s*cells\b",
        r"\s*weeks\b", r"\s*days\b", r"\s*hours\b",
        r"\s*months\b", r"\s*years\b",
        r"\s*years\b", r"\s*y\b",
        r"\s*kg\b", r"\s*g/\s*kg\b",
        r"\s*mg/\s*kg\b", r"\s*mcg/\s*kg\b",
        r"\s*mg/\s*m²\b", r"\s*mg/\s*m2\b",
        r"\s*µg/\s*m²\b", r"\s*ug/\s*m2\b",
        r"\s*mg/mL\b", r"\s*mcg/mL\b",
        r"\s*units/mL\b", r"\s*cells/mL\b",
        r"\s* IU/mL\b", r"\s* UI/mL\b",
        r"\s* IU/\s*mL\b", r"\s* UI/\s*mL\b",
        r"\s*%$", r"\s* \%$",
        r"\s*fold$", r"\s*times$",
        r"\s*range$", r"\s*limits$",
        r"\s*upper$", r"\s*lower$",
        r"\s*normal$", r"\s*reference$",
        r"\s*value$", r"\s*values$",
        r"\s*range$", r"\s*range$",
        r"\s*reference$", r"\s*reference$",
        r"\s*value$", r"\s*value$",
        r"\s*normal$", r"\s*normal$",
        r"\s*low$", r"\s*high$",
        r"\s*increased$", r"\s*decreased$",
        r"\s*elevated$", r"\s*reduced$",
        r"\s*abnormal$", r"\s*abnormal$",
        r"\s*positive$", r"\s*negative$",
        r"\s*positive$", r"\s*negative$",
    ]
    
    result = text
    for unit_pattern in units:
        result = re.sub(unit_pattern, "", result, flags=re.IGNORECASE)
    
    return result.strip()


def is_numeric_token(token: str) -> bool:
    """Check if a token is a numeric value.
    
    Args:
        token: Token to check
        
    Returns:
        True if the token appears to be numeric
    """
    # Remove common non-numeric characters
    cleaned = re.sub(r"[^0-9.\-+/]", "", token)
    
    if not cleaned:
        return False
    
    # Check if it contains digits
    if not re.search(r"\d", cleaned):
        return False
    
    # Common numeric patterns
    patterns = [
        r"^\d+$",                    # Integer: 50
        r"^\d+\.\d+$",               # Decimal: 0.5, 50.0
        r"^\d+\.\d+-\d+\.\d+$",      # Range: 0.5-1.0
        r"^\d+-\d+$",                # Range: 50-100
        r"^\d+/\d+$",                # Fraction: 1/2
        r"^\d+\.\d+–\d+\.\d+$",      # Range with en-dash
        r"^\d+–\d+$",                # Range with en-dash
        r"^\d+\s*-\s*\d+$",          # Range with space around dash
        r"^\d+\s*-\s*\d+\.\d+$",     # Range with decimal
        r"^\d+\.\d+\s*-\s*\d+\.\d+$", # Full decimal range
        r"^\d+\s*%$",                # Percentage
        r"^\d+\.\d+\s*$",            # Decimal with trailing space
        r"^\d+\.\d+$",               # Decimal without trailing space
        r"^\d+\.\d+$",               # Another decimal pattern
        r"^\d+\.\d+$",               # Yet another decimal pattern
    ]
    
    for pattern in patterns:
        if re.match(pattern, cleaned):
            return True
    
    return False