"""Native PDF text extraction and page stats (spec Phase 1, step 2).

Uses PyMuPDF. One page at a time, so the worker stays inside 512 MB RAM.
A page is flagged as scanned when it has fewer than 100 characters of native
text and at least one image.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

import pymupdf

SCANNED_MIN_CHARS = 100
READABLE_MIN_CHARS = 100


@dataclass
class PageText:
    pdf_index: int  # 1-based page index in the PDF file
    text: str
    chars: int
    image_count: int
    width: float
    height: float
    scanned: bool
    text_source: str = "native"

    def to_dict(self) -> dict:
        return asdict(self)


def page_text(page: pymupdf.Page) -> str:
    """Return the page text in block order (one text block per paragraph)."""
    blocks = [b for b in page.get_text("blocks") if b[6] == 0]  # 6: 0 = text block
    parts = [b[4].strip() for b in blocks if b[4].strip()]
    return "\n".join(parts)


def extract_page(page: pymupdf.Page, pdf_index: int) -> PageText:
    """Extract one page: text, char count, image count and the scanned flag."""
    text = page_text(page)
    image_count = len(page.get_images(full=True))
    scanned = len(text.strip()) < SCANNED_MIN_CHARS and image_count >= 1
    return PageText(
        pdf_index=pdf_index,
        text=text,
        chars=len(text),
        image_count=image_count,
        width=round(float(page.rect.width), 1),
        height=round(float(page.rect.height), 1),
        scanned=scanned,
    )


def extract_document(path: str | Path, max_pages: int | None = None) -> list[PageText]:
    """Extract every page of a PDF, in order. Does not hold page images."""
    pages: list[PageText] = []
    with pymupdf.open(str(path)) as doc:
        total = doc.page_count if max_pages is None else min(doc.page_count, max_pages)
        for i in range(total):
            pages.append(extract_page(doc[i], i + 1))
    return pages


def is_readable(text: str) -> bool:
    """A page counts as readable when it has enough text to be useful."""
    return len(text.strip()) >= READABLE_MIN_CHARS
