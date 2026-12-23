"""Pydantic schemas for synthesis output.

These schemas define the expected JSON structure for section synthesis results.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Citation(BaseModel):
    """A citation with page and quote."""
    page_pdf: int = Field(..., description="PDF page index (1-based)")
    quote: str = Field(..., description="Verbatim quote from the page")


class KeyPoint(BaseModel):
    """A key point from the section."""
    text: str = Field(..., description="Key point text (max 25 words)")
    high_yield: bool = Field(False, description="Whether this is high-yield")
    citations: List[Citation] = Field(default_factory=list, description="Citations for this point")


class TableData(BaseModel):
    """A table with data."""
    title: str = Field(..., description="Table title")
    tier: str = Field(..., description="Tier: 'source' or 'derived'")
    columns: List[str] = Field(..., description="Column headers")
    rows: List[Dict[str, Any]] = Field(..., description="Table rows")
    citations: List[Citation] = Field(default_factory=list, description="Citations for table")


class DosageItem(BaseModel):
    """A dosage information item."""
    drug: str = Field(..., description="Drug name")
    indication: str = Field(..., description="Indication")
    dose: str = Field(..., description="Dose (exactly as in source)")
    route: str = Field("", description="Route of administration")
    frequency: str = Field("", description="Frequency")
    max_dose: Optional[str] = Field(None, description="Maximum dose")
    nursing_considerations: Optional[str] = Field(None, description="Nursing considerations")
    high_yield: bool = Field(False, description="Whether this is high-yield")
    citations: List[Citation] = Field(default_factory=list, description="Citations")


class LabValueItem(BaseModel):
    """A lab value item."""
    test: str = Field(..., description="Test name")
    normal_range: str = Field(..., description="Normal range (exactly as in source)")
    unit: str = Field("", description="Unit")
    significance: Optional[str] = Field(None, description="Significance")
    citations: List[Citation] = Field(default_factory=list, description="Citations")


class RedFlagItem(BaseModel):
    """A red flag item."""
    sign_or_symptom: str = Field(..., description="Sign or symptom")
    why_it_matters: str = Field(..., description="Why this is important")
    action: Optional[str] = Field(None, description="Recommended action")
    citations: List[Citation] = Field(default_factory=list, description="Citations")


class MnemonicItem(BaseModel):
    """A mnemonic item."""
    mnemonic: str = Field(..., description="The mnemonic")
    expansion: List[str] = Field(..., description="Expanded meaning")
    tier: str = Field(..., description="Tier: 'source' or 'derived'")
    citations: List[Citation] = Field(default_factory=list, description="Citations")


class IntuitionItem(BaseModel):
    """An intuition item (AI-generated analogy)."""
    title: str = Field(..., description="Title of the intuition")
    story: str = Field(..., description="Story (max 60 words, no clinical facts)")
    relates_to_item_hint: str = Field("", description="What this relates to")


class SynthesisOutput(BaseModel):
    """Complete section synthesis output."""
    section_title: str = Field(..., description="Section title")
    key_points: List[KeyPoint] = Field(default_factory=list, description="Key points")
    tables: List[TableData] = Field(default_factory=list, description="Tables")
    dosages: List[DosageItem] = Field(default_factory=list, description="Dosages")
    lab_values: List[LabValueItem] = Field(default_factory=list, description="Lab values")
    red_flags: List[RedFlagItem] = Field(default_factory=list, description="Red flags")
    mnemonics: List[MnemonicItem] = Field(default_factory=list, description="Mnemonics")
    intuition: List[IntuitionItem] = Field(default_factory=list, description="Intuition items")
    suggested_questions: List[str] = Field(default_factory=list, description="Suggested questions")