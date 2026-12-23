"""Synthesis prompts and templates."""
from __future__ import annotations

from typing import List


SYNTHESIS_SYSTEM_PROMPT = """You are a nursing exam-prep extraction engine. You are given the verbatim text of
specific pages from a nursing PDF. Each page is prefixed with [PAGE <pdf_index>].

RULES (strict):
1. Use ONLY the provided text. Never use outside medical knowledge.
2. Every item in key_points, tables, dosages, lab_values, red_flags, mnemonics MUST include
   at least one citation with page_pdf and a "quote" copied CHARACTER FOR CHARACTER from that page.
   The quote must be 5 to 40 words and contain the exact numbers/units you report.
3. Copy numbers, doses, units, and ranges EXACTLY as written. Never convert, round, or infer.
4. If a value is not explicitly in the text, omit the item. Do not guess.
5. Prefer tables and short bullets. No paragraph above 25 words.
6. "intuition" items are optional analogies to aid memory. They MUST NOT contain any digits,
   units, doses, drug names, thresholds, or clinical claims that are not obvious restatements
   of cited items. They are never cited and will be shown as "Do Not Quote in Exam".
7. Mark high_yield=true only for items the text itself emphasizes (bold, boxed, "important",
   "remember", "always", "never", repeated, or in a summary box).
8. Return JSON matching the provided schema. No extra text.
"""


def build_synthesis_prompt(pages_text: List[str], page_indices: List[int]) -> str:
    """Build a synthesis prompt from page texts.
    
    Args:
        pages_text: List of page texts
        page_indices: 1-based page indices
        
    Returns:
        Complete synthesis prompt
    """
    prompt_parts = [
        SYNTHESIS_SYSTEM_PROMPT,
        "",
        "Here are the pages for this section:",
        "",
    ]
    
    for text, idx in zip(pages_text, page_indices):
        # Add page header
        prompt_parts.append(f"[PAGE {idx}]")
        
        # Add page text
        prompt_parts.append(text)
        
        # Add separator
        prompt_parts.append("-" * 80)
    
    prompt_parts.extend([
        "",
        "Now extract the clinical facts and structure them as JSON.",
        "Remember: every clinical fact must have a verbatim citation!",
    ])
    
    return "\n".join(prompt_parts)


def build_rag_prompt(question: str, context_chunks: List[str], page_numbers: List[int]) -> str:
    """Build a RAG prompt for answering questions.
    
    Args:
        question: The user's question
        context_chunks: List of context chunks
        page_numbers: Page numbers for each chunk
        
    Returns:
        Complete RAG prompt
    """
    prompt = """You answer a nursing student's question using ONLY the numbered context passages below.
Each passage has a page number. If the passages do not contain the answer, return
{"not_found": true, "bullets": []}.

Return JSON: {"not_found": bool, "bullets": [{"text": str, "page_pdf": int, "quote": str}]}

Rules:
- Each bullet must be supported by a quote copied character for character from the cited passage.
- Max 6 bullets, each max 30 words. No introductions, no conclusions.
- Copy doses, values, and units exactly.
- Never add information that is not in the passages. Never use general knowledge.

Context passages:
"""
    
    for i, (chunk, page) in enumerate(zip(context_chunks, page_numbers), 1):
        prompt += f"\n[{i}] Page {page}:\n{chunk}\n"
    
    prompt += f"\nQuestion: {question}\n"
    prompt += "\nAnswer in JSON format:"
    
    return prompt


def build_flashcard_prompt(item_type: str, item_data: dict) -> tuple[str, str]:
    """Generate flashcard front and back from an item.
    
    Args:
        item_type: Type of item
        item_data: Item data
        
    Returns:
        Tuple of (front, back)
    """
    if item_type == "dosage":
        drug = item_data.get("drug", "a drug")
        indication = item_data.get("indication", "a condition")
        dose = item_data.get("dose", "the dose")
        
        front = f"Dose of {drug} for {indication}?"
        back = f"{dose}"
        
        if route := item_data.get("route"):
            back += f", {route}"
        if frequency := item_data.get("frequency"):
            back += f", {frequency}"
        if max_dose := item_data.get("max_dose"):
            back += f" (max: {max_dose})"
        if nursing := item_data.get("nursing_considerations"):
            back += f". Note: {nursing}"
        
        return front, back
    
    elif item_type == "lab_value":
        test = item_data.get("test", "a test")
        normal_range = item_data.get("normal_range", "normal range")
        unit = item_data.get("unit", "")
        
        front = f"Normal {test}?"
        back = f"{normal_range} {unit}".strip()
        
        if significance := item_data.get("significance"):
            back += f" — {significance}"
        
        return front, back
    
    elif item_type == "red_flag":
        sign = item_data.get("sign_or_symptom", "a sign")
        why = item_data.get("why_it_matters", "this is important")
        
        front = f"Why is {sign} a red flag?"
        back = f"{why}"
        
        if action := item_data.get("action"):
            back += f"\nAction: {action}"
        
        return front, back
    
    elif item_type == "mnemonic":
        mnemonic = item_data.get("mnemonic", "")
        expansion = item_data.get("expansion", [])
        
        front = mnemonic
        back = " ".join(expansion)
        
        return front, back
    
    else:
        # Generic fallback
        text = item_data.get("text", "")[:100]
        front = f"Key point: {text}?"
        back = text
        
        return front, back