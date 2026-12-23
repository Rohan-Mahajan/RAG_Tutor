"""Intuition item verification.

This module ensures that intuition items (AI-generated analogies) follow the rules:
- No digits
- No units (mg, mL, etc.)
- No drug names
- Max 60 words
- Not cited
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class IntuitionVerificationResult:
    """Result of intuition verification."""
    valid: bool
    title: str
    story: str
    issues: list[str]


# Common clinical units that should not appear in intuition
CLINICAL_UNITS = {
    "mg", "mcg", "mL", "L", "g", "IU", "UI", "mmol", "mEq", "mmHg",
    "units", "cells/mL", "cells/µL", "cells/L", "/dL", "/L",
    "weeks", "days", "hours", "months", "years", "y",
    "kg", "g/kg", "mg/kg", "mcg/kg", "mg/m²", "mg/m2",
    "µg/m²", "ug/m2", "mg/mL", "mcg/mL", "units/mL", "cells/mL",
    "%", "fold", "times", "range", "limits", "upper", "lower",
    "normal", "reference", "value", "values", "range", "reference",
    "value", "value", "normal", "normal", "low", "high",
    "increased", "decreased", "elevated", "reduced", "abnormal",
    "positive", "negative", "positive", "negative",
}

# Common drug name patterns
DRUG_NAME_PATTERNS = [
    # Generic drug names (common ones)
    r"\b(acetaminophen|aspirin|ibuprofen|naproxen|metformin|lisinopril|amlodipine)\b",
    r"\b(amoxicillin|azithromycin|prednisone|albuterol|omeprazole)\b",
    r"\b(lisinopril|metoprolol|simvastatin|losartan|hydrochlorothiazide)\b",
    r"\b(furosemide|glipizide|levothyroxine|amlodipine|metformin)\b",
    # Brand names (simplified)
    r"\b(forbidden|prohibited|not\s+to\s+be\s+used)\b",
]


def verify_intuition(
    title: str,
    story: str,
    section_items: list[dict[str, Any]] | None = None,
) -> IntuitionVerificationResult:
    """Verify an intuition item.
    
    Args:
        title: Intuition title
        story: Intuition story text
        section_items: Items from the same section (for drug name checking)
        
    Returns:
        IntuitionVerificationResult
    """
    issues = []
    
    # Check story length
    word_count = len(story.split())
    if word_count > 60:
        issues.append(f"Story exceeds 60 words ({word_count} words)")
    
    # Check for digits
    if re.search(r"\d", story):
        issues.append("Story contains digits")
    
    # Check for units
    story_lower = story.lower()
    for unit in CLINICAL_UNITS:
        if unit in story_lower:
            issues.append(f"Story contains unit: {unit}")
            break  # Report only first unit found
    
    # Check for drug names
    if section_items:
        # Extract drug names from section items
        drug_names = extract_drug_names_from_items(section_items)
        
        for drug in drug_names:
            if drug.lower() in story_lower:
                issues.append(f"Story contains drug name: {drug}")
                break  # Report only first drug name
    
    # Check for other forbidden patterns
    forbidden_patterns = [
        (r"\b(do\s+not\s+quote|not\s+for\s+exam)\b", "Contains self-referential phrase"),
        (r"\b(dose|dosage|medication|prescription)\b", "Contains clinical terminology"),
        (r"\b(patient|treatment|therapy|therapy)\b", "Contains medical terms"),
        (r"\b(mortality|morbidity|prognosis)\b", "Contains clinical outcomes"),
    ]
    
    for pattern, desc in forbidden_patterns:
        if re.search(pattern, story_lower):
            issues.append(f"Contains {desc}")
            break  # Report only first forbidden pattern
    
    valid = len(issues) == 0
    
    return IntuitionVerificationResult(
        valid=valid,
        title=title,
        story=story,
        issues=issues,
    )


def extract_drug_names_from_items(
    items: list[dict[str, Any]],
) -> set[str]:
    """Extract drug names from section items.
    
    Args:
        items: List of section items
        
    Returns:
        Set of drug names
    """
    drug_names = set()
    
    for item in items:
        if item.get("kind") in ("dosage",):
            drug = item.get("payload", {}).get("drug", "")
            if drug:
                drug_names.add(drug)
    
    return drug_names


def check_intuition_rules(
    title: str,
    story: str,
    item_type: str,
) -> list[str]:
    """Check intuition rules and return issues.
    
    Args:
        title: Intuition title
        story: Intuition story text
        item_type: Type of item (should be 'intuition')
        
    Returns:
        List of issues found
    """
    issues = []
    
    if item_type != "intuition":
        issues.append(f"Expected type 'intuition', got '{item_type}'")
        return issues
    
    # Check for digits
    if re.search(r"\d", story):
        issues.append("Story contains digits")
    
    # Check for units
    story_lower = story.lower()
    for unit in CLINICAL_UNITS:
        if unit in story_lower:
            issues.append(f"Story contains unit: {unit}")
            break
    
    # Check for drug names
    drug_patterns = [
        r"\bacetaminophen\b", r"\baspirin\b", r"\bibuprofen\b",
        r"\bmetformin\b", r"\blisinopril\b", r"\bamlodipine\b",
        r"\bamoxicillin\b", r"\bazithromycin\b", r"\bprednisone\b",
        r"\balbuterol\b", r"\bomeprazole\b", r"\bmetoprolol\b",
        r"\bsimvastatin\b", r"\blosartan\b", r"\bhydrochlorothiazide\b",
    ]
    
    for pattern in drug_patterns:
        if re.search(pattern, story_lower, re.IGNORECASE):
            issues.append("Story contains drug name")
            break
    
    # Check length
    word_count = len(story.split())
    if word_count > 60:
        issues.append(f"Story exceeds 60 words ({word_count} words)")
    
    return issues


def is_valid_intuition(
    title: str,
    story: str,
    item_type: str,
) -> bool:
    """Check if an intuition item is valid.
    
    Args:
        title: Intuition title
        story: Intuition story text
        item_type: Type of item
        
    Returns:
        True if valid, False otherwise
    """
    issues = check_intuition_rules(title, story, item_type)
    return len(issues) == 0