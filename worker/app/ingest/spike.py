"""Parsing spike CLI (spec Phase 1, step 6).

Run from the worker folder:

    python -m app.ingest.spike ../eval/samples/your.pdf
    python -m app.ingest.spike your.pdf --out report.json --dpi 200 --max-pages 20

It prints one line per page and writes report.json with the per-page stats and
a summary. For each page it does:
  1. Native text with PyMuPDF, plus char and image counts.
  2. Table rows with pdfplumber (confident tables only).
  3. OCR for scanned pages: Tesseract first, Gemini vision when quality is poor.
     A table-heavy page whose native text is too short is routed to Gemini
     vision (when GEMINI_API_KEY is set).
  4. Printed page label from PDF page labels or header/footer text.

Options: --out PATH, --dpi N, --max-pages N, --no-cache, --no-gemini, --quiet.
Exit code 0 on success, 1 on error.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pdfplumber
import pymupdf

from app.ingest import extract, ocr, pagemap, tables


def _page_line(stats: dict) -> str:
    label = stats["printed_label"] or "-"
    parts = [
        f"#{stats['pdf_index']:>3}",
        f"{stats['text_source']:<14}",
        f"chars={stats['chars_final']:>5}",
        f"img={stats['image_count']}",
    ]
    if stats["scanned"]:
        conf = stats["ocr_confidence"]
        conf_text = "-" if conf is None else f"{conf:g}"
        parts.append(f"conf={conf_text}")
        parts.append(f"ocr={stats['ocr_seconds']}s")
    if stats["table_count"]:
        state = "ok" if stats["table_confident"] else "low"
        parts.append(f"tables={stats['table_count']}({state})")
    if stats["table_like"]:
        parts.append("table-like")
    parts.append(f"label={label}")
    if stats.get("note"):
        parts.append(f"note={stats['note']}")
    return "  ".join(parts)


def run_spike(
    pdf_path: str | Path,
    *,
    out_path: str | Path = "report.json",
    dpi: int | None = None,
    max_pages: int | None = None,
    use_cache: bool = True,
    use_gemini: bool = True,
    quiet: bool = False,
) -> dict:
    """Run the parsing spike on one PDF and write the report file."""
    path = Path(pdf_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    started = time.perf_counter()
    file_hash = ocr.file_sha256(path)
    pages: list[dict] = []
    gemini_calls = 0
    ocr_seconds = 0.0
    ocr_pages = 0

    with pymupdf.open(str(path)) as doc:
        total_in_file = doc.page_count
        limit = total_in_file if max_pages is None else min(total_in_file, max_pages)
        with pdfplumber.open(str(path)) as plumber:
            for i in range(limit):
                page_no = i + 1
                fitz_page = doc[i]
                page_started = time.perf_counter()

                extracted = extract.extract_page(fitz_page, page_no)
                label = pagemap.printed_label(doc, i, extracted.text)

                table_result = tables.TableResult()
                if not extracted.scanned:
                    table_result = tables.extract_tables(plumber.pages[i])

                text_source = extracted.text_source
                text_final = extracted.text
                ocr_confidence: float | None = None
                ocr_words: int | None = None
                ocr_psm: int | None = None
                page_ocr_seconds = 0.0
                ocr_cached = False
                note = ""

                table_like = tables.is_table_heavy(table_result, extracted.text)

                if extracted.scanned:
                    result = ocr.ocr_page(
                        fitz_page,
                        page_no,
                        file_hash,
                        dpi=dpi,
                        table_like=table_like or tables.looks_table_like(extracted.text),
                        use_gemini=use_gemini,
                        use_cache=use_cache,
                    )
                    text_source = result.source
                    text_final = result.text
                    ocr_confidence = result.mean_confidence
                    ocr_words = result.words
                    ocr_psm = result.psm
                    page_ocr_seconds = result.seconds
                    ocr_cached = result.cached
                    gemini_calls += result.gemini_calls
                    note = result.note
                    ocr_seconds += page_ocr_seconds
                    ocr_pages += 1
                    table_like = table_like or tables.looks_table_like(text_final)
                elif table_like and not extract.is_readable(extracted.text):
                    # Text path failed on a table-heavy page: route to Gemini vision.
                    if use_gemini and os.environ.get("GEMINI_API_KEY", "").strip():
                        result = ocr.gemini_vision_page(
                            fitz_page,
                            page_no,
                            file_hash,
                            dpi=dpi,
                            use_cache=use_cache,
                        )
                        text_source = result.source
                        text_final = result.text
                        ocr_words = result.words
                        page_ocr_seconds = result.seconds
                        ocr_cached = result.cached
                        gemini_calls += result.gemini_calls
                        note = result.note
                        if result.poor:
                            note = "table-heavy page: Gemini vision returned empty text"
                    else:
                        note = "table-heavy page has little text; Gemini vision skipped"
                elif table_result.confident:
                    note = "confident table rows kept"

                stats = {
                    "pdf_index": page_no,
                    "printed_label": label,
                    "width": extracted.width,
                    "height": extracted.height,
                    "image_count": extracted.image_count,
                    "chars_native": extracted.chars,
                    "scanned": extracted.scanned,
                    "text_source": text_source,
                    "chars_final": len(text_final),
                    "words_final": len(text_final.split()),
                    "readable": extract.is_readable(text_final),
                    "table_count": table_result.count,
                    "table_confident": table_result.confident,
                    "table_like": table_like,
                    "table_rows": len(table_result.rows) if table_result.rows else 0,
                    "ocr_dpi": dpi if extracted.scanned else None,
                    "ocr_psm": ocr_psm,
                    "ocr_confidence": ocr_confidence,
                    "ocr_words": ocr_words,
                    "ocr_seconds": page_ocr_seconds,
                    "ocr_cached": ocr_cached,
                    "note": note,
                    "page_seconds": round(time.perf_counter() - page_started, 2),
                }
                pages.append(stats)
                if not quiet:
                    print(_page_line(stats), flush=True)

    processed = len(pages)
    readable = sum(1 for p in pages if p["readable"])
    sources = {ocr.SOURCE_NATIVE: 0, ocr.SOURCE_TESSERACT: 0, ocr.SOURCE_GEMINI: 0}
    for p in pages:
        sources[p["text_source"]] = sources.get(p["text_source"], 0) + 1

    total_seconds = round(time.perf_counter() - started, 2)
    report = {
        "file": str(path),
        "file_name": path.name,
        "sha256": file_hash,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "pages_in_file": total_in_file,
        "pages_processed": processed,
        "summary": {
            "readable_pages": readable,
            "readable_pct": round(100.0 * readable / processed, 1) if processed else 0.0,
            "text_source": sources,
            "scanned_pages": sum(1 for p in pages if p["scanned"]),
            "table_pages": sum(1 for p in pages if p["table_confident"]),
            "table_like_pages": sum(1 for p in pages if p["table_like"]),
            "gemini_calls": gemini_calls,
            "ocr_page_seconds_total": round(ocr_seconds, 2),
            "ocr_seconds_per_page": round(ocr_seconds / ocr_pages, 2) if ocr_pages else None,
            "seconds_total": total_seconds,
        },
        "pages": pages,
    }

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if not quiet:
        s = report["summary"]
        print(
            f"\nPages: {processed}/{total_in_file}  Readable: {readable} "
            f"({s['readable_pct']}%)  Sources: native={sources[ocr.SOURCE_NATIVE]} "
            f"tesseract={sources[ocr.SOURCE_TESSERACT]} gemini={sources[ocr.SOURCE_GEMINI]}"
        )
        print(
            f"Tables: {s['table_pages']} confident, {s['table_like_pages']} table-like  "
            f"Gemini calls: {gemini_calls}  OCR: {s['ocr_page_seconds_total']}s "
            f"({s['ocr_seconds_per_page']}s/page)  Total: {total_seconds}s"
        )
        print(f"Report: {out}")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="NurseDeck parsing spike (Phase 1)")
    parser.add_argument("pdf", help="Path to a PDF file")
    parser.add_argument("--out", default="report.json", help="Report path (default report.json)")
    parser.add_argument("--dpi", type=int, default=None, help="OCR DPI, 150-300 (default 200)")
    parser.add_argument("--max-pages", type=int, default=None, help="Stop after N pages")
    parser.add_argument("--no-cache", action="store_true", help="Do not read or write OCR cache")
    parser.add_argument("--no-gemini", action="store_true", help="Never call Gemini vision")
    parser.add_argument("--quiet", action="store_true", help="Print no per-page lines")
    args = parser.parse_args(argv)

    try:
        run_spike(
            args.pdf,
            out_path=args.out,
            dpi=args.dpi,
            max_pages=args.max_pages,
            use_cache=not args.no_cache,
            use_gemini=not args.no_gemini,
            quiet=args.quiet,
        )
    except Exception as exc:  # noqa: BLE001 - CLI must show the error and fail
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
