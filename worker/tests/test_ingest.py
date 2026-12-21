from __future__ import annotations

from pathlib import Path

import pymupdf
import pytest

from app.ingest import extract, ocr, pagemap, spike, tables


def _make_text_pdf(path: Path, pages: int = 2) -> Path:
    doc = pymupdf.open()
    for number in range(1, pages + 1):
        page = doc.new_page(width=612, height=792)
        page.insert_text((72, 72), f"Drug dosage table page {number}", fontsize=12)
        page.insert_text(
            (72, 100),
            "Paracetamol 500 mg every 6 hours. Maximum 4 g per day. " * 3,
            fontsize=10,
        )
    doc.save(str(path))
    doc.close()
    return path


def _make_scan_pdf(path: Path) -> Path:
    source = _make_text_pdf(path.with_suffix(".src.pdf"), pages=1)
    with pymupdf.open(str(source)) as src:
        pixmap = src[0].get_pixmap(dpi=100, colorspace=pymupdf.csGRAY)
        png = pixmap.tobytes("png")
    doc = pymupdf.open()
    page = doc.new_page(width=612, height=792)
    page.insert_image(page.rect, stream=png)
    doc.save(str(path))
    doc.close()
    return path


def test_extract_native_page(tmp_path: Path) -> None:
    pdf = _make_text_pdf(tmp_path / "text.pdf")
    pages = extract.extract_document(pdf)
    assert len(pages) == 2
    first = pages[0]
    assert first.pdf_index == 1
    assert "Paracetamol 500 mg" in first.text
    assert first.chars > extract.SCANNED_MIN_CHARS
    assert first.scanned is False
    assert first.image_count == 0
    assert first.text_source == "native"


def test_extract_flags_scanned_page(tmp_path: Path) -> None:
    pdf = _make_scan_pdf(tmp_path / "scan.pdf")
    pages = extract.extract_document(pdf)
    assert len(pages) == 1
    page = pages[0]
    assert page.chars < extract.SCANNED_MIN_CHARS
    assert page.image_count >= 1
    assert page.scanned is True
    assert extract.is_readable(page.text) is False


def test_table_helpers() -> None:
    rows = [["Drug", "Dose"], ["Paracetamol", "500 mg"], ["Ibuprofen", ""]]
    assert tables.is_confident(rows) is True
    assert tables.is_confident([["only one column"]]) is False
    markdown = tables.to_markdown(rows)
    assert "| Drug | Dose |" in markdown
    assert "| Paracetamol | 500 mg |" in markdown
    assert tables.looks_table_like("no columns here\njust words\n") is False
    column_text = "\n".join(
        f"{name}    500 mg    every 6 hours    1 tablet" for name in ["A", "B", "C", "D"]
    )
    assert tables.looks_table_like(column_text) is True


def test_extract_tables_on_drawn_grid(tmp_path: Path) -> None:
    import pdfplumber

    pdf = tmp_path / "grid.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=200)
    xs = [40, 200, 360]
    ys = [40, 80, 120, 160]
    for y in ys:
        page.draw_line((xs[0], y), (xs[-1], y))
    for x in xs:
        page.draw_line((x, ys[0]), (x, ys[-1]))
    cells = [
        (0, 0, "Drug"), (0, 1, "Dose"), (1, 0, "Paracetamol"), (1, 1, "500 mg"),
        (2, 0, "Ibuprofen"), (2, 1, "400 mg"),
    ]
    for row, col, label in cells:
        page.insert_text((xs[col] + 8, ys[row] + 24), label, fontsize=11)
    doc.save(str(pdf))
    doc.close()

    with pdfplumber.open(str(pdf)) as plumber:
        result = tables.extract_tables(plumber.pages[0])
    assert result.confident is True
    assert result.rows is not None
    flat = " ".join(" ".join(row) for row in result.rows)
    assert "Paracetamol" in flat
    assert "500 mg" in flat


def test_pagemap_from_text_and_page_labels() -> None:
    assert pagemap.label_from_text("12\nBody text here") == "12"
    assert pagemap.label_from_text("Body text\nPage 7") == "7"
    assert pagemap.label_from_text("Body text\nxii") == "xii"
    assert pagemap.label_from_text("Body text only") is None

    doc = pymupdf.open()
    for _ in range(3):
        doc.new_page()
    doc.set_page_labels([{"startpage": 0, "prefix": "", "style": "D", "firstpagenum": 1}])
    assert pagemap.label_from_page_labels(doc, 0) == "1"
    assert pagemap.label_from_page_labels(doc, 2) == "3"
    doc.close()


def test_ocr_poor_quality_rule() -> None:
    assert ocr.is_poor_quality(0, 0.0) is True
    assert ocr.is_poor_quality(2, 95.0) is True
    assert ocr.is_poor_quality(20, 59.9) is True
    assert ocr.is_poor_quality(20, 80.0) is False


def test_ocr_tesseract_and_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = _make_scan_pdf(tmp_path / "scan.pdf")
    monkeypatch.setenv("OCR_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr(ocr, "tesseract_available", lambda: True)

    calls = {"count": 0}

    def fake_tesseract(image, lang, psm):
        calls["count"] += 1
        return "Paracetamol 500 mg every 6 hours", 6, 88.5

    monkeypatch.setattr(ocr, "_run_tesseract_image", fake_tesseract)

    with pymupdf.open(str(pdf)) as doc:
        page = doc[0]
        first = ocr.ocr_page(page, 1, "abc123hash", dpi=150, use_gemini=False, use_cache=True)
        second = ocr.ocr_page(page, 1, "abc123hash", dpi=150, use_gemini=False, use_cache=True)

    assert first.source == "ocr_tesseract"
    assert first.words == 6
    assert first.mean_confidence == 88.5
    assert first.poor is False
    assert first.cached is False
    assert first.gemini_calls == 0
    assert second.cached is True
    assert second.text == first.text
    assert calls["count"] == 1


def test_ocr_gemini_fallback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = _make_scan_pdf(tmp_path / "scan.pdf")
    monkeypatch.setenv("OCR_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setattr(ocr, "tesseract_available", lambda: True)
    monkeypatch.setattr(ocr, "_run_tesseract_image", lambda image, lang, psm: ("x", 1, 12.0))
    monkeypatch.setattr(ocr, "_run_gemini_vision", lambda png, key: "Gemini text on page")

    with pymupdf.open(str(pdf)) as doc:
        result = ocr.ocr_page(doc[0], 1, "abc123hash", dpi=150, use_gemini=True, use_cache=True)

    assert result.source == "ocr_gemini"
    assert result.text == "Gemini text on page"
    assert result.gemini_calls == 1
    assert result.poor is False


def test_gemini_vision_page(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf = _make_scan_pdf(tmp_path / "scan.pdf")
    monkeypatch.setenv("OCR_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = {"count": 0}

    def fake_gemini(png, key):
        calls["count"] += 1
        return "| Drug | Dose |\n| --- | --- |\n| Paracetamol | 500 mg |"

    monkeypatch.setattr(ocr, "_run_gemini_vision", fake_gemini)

    with pymupdf.open(str(pdf)) as doc:
        first = ocr.gemini_vision_page(doc[0], 1, "abc123hash", dpi=150, use_cache=True)
        second = ocr.gemini_vision_page(doc[0], 1, "abc123hash", dpi=150, use_cache=True)

    assert first.source == "ocr_gemini"
    assert first.gemini_calls == 1
    assert first.cached is False
    assert "Paracetamol" in first.text
    assert "table-heavy" in first.note
    assert second.gemini_calls == 0
    assert second.cached is True
    assert calls["count"] == 1


def test_spike_table_route_skips_without_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    pdf = tmp_path / "table.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=400, height=300)
    rows = ["A    500 mg    2    3", "B    250 mg    1    4", "C    100 mg    3    2", "D    50 mg    1    5"]
    for i, row in enumerate(rows):
        page.insert_text((40, 60 + i * 16), row, fontsize=9)
    doc.save(str(pdf))
    doc.close()

    out = tmp_path / "report.json"
    assert spike.main([str(pdf), "--out", str(out), "--quiet", "--no-gemini"]) == 0
    import json

    stats = json.loads(out.read_text(encoding="utf-8"))["pages"][0]
    assert stats["table_like"] is True
    assert stats["text_source"] == "native"
    assert "Gemini vision skipped" in stats["note"]


def test_spike_writes_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    pdf = _make_text_pdf(tmp_path / "sample.pdf", pages=1)
    out = tmp_path / "report.json"
    code = spike.main([str(pdf), "--out", str(out), "--quiet"])
    assert code == 0
    assert out.is_file()
    import json

    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["pages_processed"] == 1
    assert report["summary"]["readable_pages"] == 1
    assert report["summary"]["text_source"]["native"] == 1
    assert report["pages"][0]["text_source"] == "native"
    assert report["pages"][0]["readable"] is True


def test_spike_missing_file_returns_error(tmp_path: Path) -> None:
    code = spike.main([str(tmp_path / "missing.pdf"), "--quiet"])
    assert code == 1
