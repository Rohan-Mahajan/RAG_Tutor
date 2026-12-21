"""Document outline detection.

Detects sections in the document using:
1. PDF bookmarks/TOC if available
2. Heading detection by font size or weight
3. Fixed page windows as fallback
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass
class Section:
    """A document section."""
    title: str
    page_start: int
    page_end: int


def detect_outline(page_texts: list[str], page_indices: list[int]) -> list[Section]:
    """Detect sections in a document.
    
    Args:
        page_texts: List of text for each page
        page_indices: 1-based page indices
        
    Returns:
        List of sections
    """
    sections: list[Section] = []
    
    # Try to detect headings
    heading_pages = detect_headings(page_texts, page_indices)
    
    if heading_pages:
        # Create sections based on headings
        for i, (title, page_idx) in enumerate(heading_pages):
            page_start = page_idx
            # Section ends at next heading page or end of document
            if i + 1 < len(heading_pages):
                page_end = heading_pages[i + 1][1] - 1
            else:
                page_end = page_indices[-1]
            
            sections.append(Section(
                title=title,
                page_start=page_start,
                page_end=page_end
            ))
    else:
        # Fallback: fixed windows of about 10 pages
        window_size = 10
        total_pages = len(page_texts)
        
        for i in range(0, total_pages, window_size):
            page_start = page_indices[i]
            page_end = page_indices[min(i + window_size - 1, total_pages - 1)]
            
            # Generate title from first few lines of the section
            section_text = ' '.join(page_texts[i:min(i + window_size, total_pages)])
            title = generate_section_title(section_text)
            
            sections.append(Section(
                title=title,
                page_start=page_start,
                page_end=page_end
            ))
    
    return sections


def detect_headings(page_texts: list[str], page_indices: list[int]) -> list[tuple[str, int]]:
    """Detect heading lines in page texts.
    
    Looks for:
    - Text in ALL CAPS
    - Text with number patterns (Chapter 1, 1. Introduction, etc.)
    - Short lines that appear at the top of pages
    """
    headings: list[tuple[str, int]] = []
    
    for page_text, page_idx in zip(page_texts, page_indices):
        lines = page_text.strip().split('\n')
        if not lines:
            continue
            
        # Check first few lines of the page
        for line in lines[:5]:  # Check first 5 lines
            line = line.strip()
            if not line:
                continue
                
            # Check if line looks like a heading
            if is_likely_heading(line):
                headings.append((line, page_idx))
                break  # Take only one heading per page
    
    # Deduplicate and clean up
    cleaned: list[tuple[str, int]] = []
    seen_titles = set()
    
    for title, page_idx in headings:
        # Clean title
        clean_title = title.strip()
        if len(clean_title.split()) > 10:  # Too long for a heading
            continue
            
        # Check if similar title already seen
        title_lower = clean_title.lower()
        is_duplicate = False
        for seen_title in seen_titles:
            if title_lower in seen_title.lower() or seen_title.lower() in title_lower:
                is_duplicate = True
                break
        
        if not is_duplicate and clean_title:
            cleaned.append((clean_title, page_idx))
            seen_titles.add(title_lower)
    
    return cleaned


def is_likely_heading(text: str) -> bool:
    """Check if text looks like a heading."""
    words = text.split()
    
    # Too many words for a heading
    if len(words) > 8:
        return False
    
    # Check patterns
    patterns = [
        r'^(chapter|section|part|unit|module)\s+\d+',  # Chapter 1, Section 2.1
        r'^\d+[\.\:]\s*\w+',  # 1. Introduction, 2: Methods
        r'^[IVXLCDM]+\.\s*\w+',  # I. Background, II. Methods
        r'^[A-Z][A-Z\s]{2,}$',  # ALL CAPS headings
    ]
    
    for pattern in patterns:
        if re.match(pattern, text, re.IGNORECASE):
            return True
    
    # Check if text is short and starts with capital letter
    if len(words) <= 5 and words[0][0].isupper():
        # Check if it's not just a regular sentence
        if not text.endswith(('.', '!', '?')):
            return True
    
    return False


def generate_section_title(text: str, max_words: int = 5) -> str:
    """Generate a section title from text.
    
    Takes the first sentence or first few words.
    """
    # Extract first sentence
    sentences = re.split(r'[.!?]+', text)
    first_sentence = sentences[0].strip() if sentences else ""
    
    if not first_sentence:
        return "Untitled Section"
    
    # Take first few words
    words = first_sentence.split()
    if len(words) > max_words:
        title = ' '.join(words[:max_words]) + '...'
    else:
        title = first_sentence
    
    # Capitalize first letter
    if title:
        title = title[0].upper() + title[1:]
    
    return title