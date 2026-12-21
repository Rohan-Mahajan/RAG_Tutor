# Parsing Findings (Phase 1 spike)

Status: first run done on one public-domain sample. Real nursing PDFs, the
20-page hand review and the Render Free timing are still TODO (see the end).

Last run: 21 Dec 2026

## What was built

- `worker/app/ingest/extract.py`: PyMuPDF text in block order, char count,
  image count, scanned flag (under 100 chars and at least 1 image).
- `worker/app/ingest/ocr.py`: Tesseract first (200 DPI gray, `--psm 3`, plus
  `--psm 6` on table-like pages), quality from word count and mean confidence,
  Gemini vision (`GEMINI_MODEL_FAST`) only when quality is poor and
  `GEMINI_API_KEY` is set. OCR results are cached by file hash, page and options.
- `worker/app/ingest/tables.py`: pdfplumber table rows. Confident tables are
  kept (at least 2 rows, 2 columns, 50% filled cells); low-confidence tables
  are dropped and the plain text is kept. A table-heavy page whose native text
  is too short (under 100 chars) is routed to Gemini vision when
  `GEMINI_API_KEY` is set; without a key the page keeps its text and the
  report notes the skip.
- `worker/app/ingest/pagemap.py`: PDF page labels first, then a lone page
  number in the header or footer text, else null.
- `worker/app/ingest/spike.py`: CLI `python -m app.ingest.spike file.pdf`
  prints per-page stats and writes `report.json`.
- `worker/tests/test_ingest.py`: 12 tests. They cover native extraction, scan
  detection, table helpers, pagemap, OCR cache, the Gemini fallback path and
  the table-heavy page route to Gemini vision (mocked). Tesseract itself is
  not needed to run the tests.

## Samples used

Sample PDFs are in `eval/samples/` (gitignored).

| Sample | Source | Pages | Notes |
|---|---|---|---|
| `cdc-child-schedule.pdf` | CDC child and adolescent immunization schedule 2025 (US government work, public domain) | 18 | Native text, table-heavy, a drug/table-like document |
| `cdc-child-schedule-scan.pdf` | Pages 1–2 of the same PDF, rasterized at 150 DPI to JPEG and placed as images | 2 | Scanned sample (no native text) |

## Results

### Native sample (18 pages)

| Metric | Value |
|---|---|
| Readable pages (100+ chars) | 18 of 18 (100%) |
| Text source | native 18 |
| Pages with a confident pdfplumber table | 5 (pages 1, 3, 16, 17, 18; page 1 has 37 rows) |
| Pages flagged table-like | 17 |
| Printed page labels found | 0 (the PDF has no page labels and no footer page number) |
| Gemini calls | 0 |
| Total time (PyMuPDF + pdfplumber + JSON) | 5.4 s (about 0.3 s/page) |

### Scanned sample (2 pages, Tesseract 5.3.4, 200 DPI)

| Page | Source | PSM | Mean conf | Words | OCR time | Token recall vs native page |
|---|---|---|---|---|---|---|
| 1 (schedule table) | ocr_tesseract | 3 | 90.2 | 558 | 38.5 s | 0.991 (230 native tokens) |
| 2 (notes + table) | ocr_tesseract | 3 | 86.3 | 233 | 13.3 s (+18.4 s for psm 6, not chosen) | 0.852 (115 native tokens) |

- Page 2 is table-like, so the spike also tried `--psm 6`: mean conf 69.8,
  243 words. The psm 3 result had a higher score, so psm 3 was kept.
- Gemini vision was not called: mean confidence stayed above 60 on both pages.
  The Gemini fallback path is covered by a mocked test only. It has not been
  tried with a real key yet.
- Cache: a second run of the same scan took 0.56 s total (OCR 0.28 s/page)
  because both pages came from the cache.
- OCR text has real errors: "13-valent" was missed on page 1, and page 2 has
  more word errors (0.852 recall). Table cells are not columns in the Tesseract
  text; rows read as separate lines. pdfplumber finds no tables on scan pages
  (no vector lines), so scanned tables stay as plain text unless vision is used.

## Timing note

The 38.5 s and 13.3 s numbers come from this cloud VM, not from Render Free
(0.1 CPU, 512 MB). On Render Free, expect much slower OCR per page. Measure
one scanned page in the Render Shell before the decision gate is final.

## Decision gate (status: partly open)

- Native text on table pages is good (100% readable, 5 confident tables) →
  keep native extraction as the default. Do not send native table pages to
  vision by default.
- Tesseract takes tens of seconds per scanned page on this VM → run Tesseract
  only on pages flagged as scanned (already the case).
- Open: Render Free seconds per scanned page. If it is too slow, change the
  order for scanned pages to Gemini vision first and watch the daily quota.
- Open: quality of the Gemini vision fallback on a real scanned table page.

## TODO before Phase 1 is done

- [ ] Add 3–5 real nursing PDFs to `eval/samples/` (one table-heavy, one
      scanned, one two-column, one mixed). Copyrighted files stay local.
- [ ] Inspect 20 pages per sample by hand, especially drug tables.
- [ ] Run the smoke test with real keys, then run the spike on one scanned
      table page with `GEMINI_API_KEY` set and record Gemini call counts.
- [ ] Measure OCR seconds per page in the Render Shell (0.1 CPU) and write the
      number here.
- [ ] Check the page-label reader on a PDF that has printed page numbers and on
      one with PDF page labels.
