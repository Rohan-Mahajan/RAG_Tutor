# Changelog

Short notes per build phase (spec Section 14).

## Phase 0 — Skeleton, keys and free-tier baseline

- Next.js 16 app in `web/` with TypeScript, Tailwind, shadcn/ui (dark by default) and a skeleton home page with the study-aid disclaimer.
- FastAPI worker in `worker/` with `GET /health`, CORS from `WEB_ORIGINS`, and a Dockerfile with Tesseract.
- `worker/app/llm/smoke.py` checks Gemini text JSON, Gemini embeddings (768 dims) and Groq chat.
- First migration: `vector` and `pg_trgm` extensions, private `pdfs` bucket, owner-only storage policies.
- CI workflow runs web lint, typecheck, build and worker ruff + pytest.
- `docs/free-tier-limits.md` template for today's free-tier numbers.
- User tasks still open: real keys and smoke test run, Supabase link and push, Render and Vercel deploy.

## Phase 1 — Parsing spike

- `worker/app/ingest/extract.py`: PyMuPDF text in block order, char and image counts, scanned flag (under 100 chars and at least one image).
- `worker/app/ingest/ocr.py`: Tesseract first (200 DPI gray, `--psm 3`, plus `--psm 6` on table-like pages), quality from words and mean confidence, Gemini vision fallback when quality is poor, OCR cache by file hash and page.
- `worker/app/ingest/tables.py`: pdfplumber rows; confident tables kept, low-confidence tables dropped (text kept).
- `worker/app/ingest/pagemap.py`: PDF page labels, then a lone header/footer page number, else null.
- `worker/app/ingest/spike.py`: CLI `python -m app.ingest.spike file.pdf` tells per-page stats and writes `report.json`. Table-heavy pages whose native text is too short go to Gemini vision when a key is set.
- `worker/tests/test_ingest.py`: 12 tests for the above (OCR and Gemini mocked, no keys needed).
- First run on the CDC child immunization schedule (public domain, 18 pages): 18/18 readable, 5 confident tables, 0 Gemini calls. Scanned copy of pages 1–2: Tesseract confidence 90.2 and 86.3. See `docs/parsing-findings.md`.
- Open: real nursing samples, 20-page hand review, Render Free OCR timing, Gemini vision with a real key.

## Phase 2 — Database, auth, upload

- Second migration (`20261221000002_schema_and_rls.sql`): all Section 10 tables, `pages.text_source` with `native` / `ocr_tesseract` / `ocr_gemini`, `chunks.embedding` as `extensions.vector(768)` with GIN and HNSW indexes, and owner-only RLS policies for every table.
- Email magic-link sign-in with `@supabase/ssr` (browser and server clients, `/login`, `/auth/callback`). `proxy.ts` (Next 16 name for middleware) refreshes the session and protects `/`, `/d/*` and `/settings`.
- Library page with `UploadCard`: checks type, size, `%PDF-` magic bytes, computes SHA-256 in the browser, skips duplicates by hash, gets a signed upload URL, uploads to `pdfs/{user_id}/{document_id}.pdf`, then inserts `documents` (queued) and `jobs` (ingest).
- Settings page with storage used (of 1 GB) and Delete document, which removes the storage object and the row (child rows cascade).
- Placeholder document page `/d/[id]` (dashboard comes in Phase 4).
- RLS integration tests in `worker/tests/test_rls.py` (7 tests, skipped until Supabase env vars are set). Setup steps in `docs/phase-2-setup.md`.
- Open: push the migrations, set env vars, run the RLS tests, test upload and delete on a phone and a laptop.
