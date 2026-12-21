"""Printed page labels (spec Phase 1, step 4).

Order:
1. PDF page labels (the built-in PDF page-label tree).
2. A lone page number in the header or footer text.
3. Null when neither exists.
"""

from __future__ import annotations

import re

import pymupdf

_NUMBER_LINE_RE = re.compile(
    r"^(?:page\s+)?(\d{1,4}|[ivxlcdm]{1,7})$", re.IGNORECASE
)


def _format_label(style: str, number: int) -> str:
    if style == "D":
        return str(number)
    if style == "r":
        return _to_roman(number).lower()
    if style == "R":
        return _to_roman(number)
    if style == "a":
        return chr(ord("a") + (number - 1) % 26)
    if style == "A":
        return chr(ord("A") + (number - 1) % 26)
    return ""


def _to_roman(number: int) -> str:
    if number <= 0:
        return ""
    values = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
    ]
    out = []
    for value, symbol in values:
        while number >= value:
            out.append(symbol)
            number -= value
    return "".join(out)


def label_from_page_labels(doc: pymupdf.Document, index: int) -> str | None:
    """Read the PDF page-label tree for a 0-based page index."""
    try:
        labels = doc.get_page_labels()
    except Exception:  # noqa: BLE001 - a broken label tree means "no labels"
        return None
    if not labels:
        return None

    active = None
    for entry in labels:
        if entry.get("startpage", 0) <= index:
            active = entry
        else:
            break
    if active is None:
        return None

    style = active.get("style") or ""
    prefix = active.get("prefix") or ""
    number = int(active.get("firstpagenum", 1)) + (index - int(active.get("startpage", 0)))
    return f"{prefix}{_format_label(style, number)}" if (prefix or style) else None


def label_from_text(text: str) -> str | None:
    """Use the first or last short line when it is only a page number."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return None
    for candidate in (lines[0], lines[-1]):
        if len(candidate) > 20:
            continue
        match = _NUMBER_LINE_RE.match(candidate)
        if match:
            return match.group(1)
    return None


def printed_label(doc: pymupdf.Document, index: int, text: str) -> str | None:
    """Printed page label for a 0-based page index, or None."""
    label = label_from_page_labels(doc, index)
    if label:
        return label
    return label_from_text(text)
