"""Table extraction with pdfplumber (spec Phase 1, step 5).

Rules:
- Return table rows when pdfplumber finds a confident table.
- When a table is not confident, keep the plain page text.
- Mark a page as table-like so the caller can route it to Tesseract
  (--psm 6) or Gemini vision when the text path fails.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

import pdfplumber

MIN_TABLE_ROWS = 2
MIN_TABLE_COLS = 2
MIN_CELL_FILL_RATIO = 0.5
MIN_TABLE_HEAVY_ROWS = 3


@dataclass
class TableResult:
    count: int = 0
    confident: bool = False
    rows: list[list[str]] | None = None  # first confident table
    markdown: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _clean_cell(value: object) -> str:
    if value is None:
        return ""
    return " ".join(str(value).split())


def _clean_table(raw: list[list[object]]) -> list[list[str]]:
    return [[_clean_cell(cell) for cell in row] for row in raw if row is not None]


def is_confident(table: list[list[str]]) -> bool:
    """A table is confident with enough rows, columns and filled cells."""
    if len(table) < MIN_TABLE_ROWS:
        return False
    width = max(len(row) for row in table)
    if width < MIN_TABLE_COLS:
        return False
    cells = [cell for row in table for cell in row]
    filled = sum(1 for cell in cells if cell)
    return filled / len(cells) >= MIN_CELL_FILL_RATIO


def to_markdown(table: list[list[str]]) -> str:
    """Render rows as a Markdown table (header row = first row)."""
    width = max(len(row) for row in table)
    rows = [row + [""] * (width - len(row)) for row in table]

    def line(row: list[str]) -> str:
        return "| " + " | ".join(cell.replace("|", "\\|") for cell in row) + " |"

    out = [line(rows[0]), "| " + " | ".join(["---"] * width) + " |"]
    out.extend(line(row) for row in rows[1:])
    return "\n".join(out)


def extract_tables(plumber_page: pdfplumber.page.Page) -> TableResult:
    """Find tables on one pdfplumber page. Keep only confident tables."""
    try:
        raw_tables = plumber_page.extract_tables() or []
    except Exception:  # noqa: BLE001 - a broken page must not stop the run
        return TableResult()

    cleaned = [_clean_table(raw) for raw in raw_tables if raw]
    good = [table for table in cleaned if is_confident(table)]
    if not good:
        return TableResult(count=len(cleaned), confident=False)
    first = good[0]
    return TableResult(
        count=len(good),
        confident=True,
        rows=first,
        markdown=to_markdown(first),
    )


_NUMBER_RE = re.compile(r"\d")
_LINE_RE = re.compile(r"\S+(?: {2,}\S+){2,}")


def looks_table_like(text: str) -> bool:
    """Text heuristic for pages with rows of numbers or wide column gaps.

    Used for pages without vector tables (scans) and as a fallback when
    pdfplumber finds nothing.
    """
    hits = 0
    for line in text.splitlines():
        stripped = line.strip()
        if len(stripped) < 12:
            continue
        numbers = len(_NUMBER_RE.findall(stripped))
        wide_gaps = bool(_LINE_RE.search(stripped)) and numbers >= 2
        number_row = numbers >= 4 and len(stripped.split()) >= 4
        if wide_gaps or number_row:
            hits += 1
    return hits >= 4


def is_table_heavy(result: TableResult, text: str) -> bool:
    """A page is table-like when a confident table spans several rows, or the
    text looks like columns of numbers."""
    if result.confident and result.rows is not None and len(result.rows) >= MIN_TABLE_HEAVY_ROWS:
        return True
    return looks_table_like(text)
