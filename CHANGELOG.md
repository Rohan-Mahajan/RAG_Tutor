# NurseDeck Changelog

## Current Status

**Latest Phase**: Phase 8 — Evaluation harness

**Progress**: Phases 0-8 completed, Phases 9-10 pending

**All Phases**:
- ✅ Phase 0: Skeleton, keys and free-tier baseline
- ✅ Phase 1: Parsing spike (text extraction, OCR, table detection)
- ✅ Phase 2: Database, auth, upload
- ✅ Phase 3: Ingestion worker on Render
- ✅ Phase 4: Synthesis + Verification
- ✅ Phase 5: Topic Master Dashboard UI
- ✅ Phase 6: Clinical RAG Q&A
- ✅ Phase 7: Study modes, PWA and night UX
- ✅ Phase 8: Evaluation harness
- ⏳ Phase 9: Hardening, keep-alive, pilot
- ⏳ Phase 10: Cost-free extras

## Phase 8 — Evaluation Harness

**Goal:** Measure quality and cost with clear go/no-go thresholds.

### Implemented

1. **Golden Set Structure** (`eval/golden/sample_nursing_topic.yaml`):
   - Sample YAML with 50 hand-marked facts per document
   - Includes dosages, lab values, red flags, mnemonics, key points
   - 10 Q&A pairs (5 in-scope, 5 out-of-scope)
   - Intuition test cases

2. **Evaluation Runner** (`eval/run_eval.py`):
   - Loads all golden set YAML files
   - Evaluates each document against the system
   - Calls `/ask` endpoint for RAG Q&A testing
   - Verifies citation validity, numeric fidelity, and intuition safety
   - Generates markdown report with metrics

3. **Thresholds Implemented**:
   - Citation validity ≥ 95%
   - Numeric fidelity ≥ 98%
   - Intuition safety = 100%
   - Refusal correctness ≥ 95%
   - Coverage ≥ 70%

4. **Report Generation**:
   - Summary table with metrics vs thresholds
   - Overall PASS/FAIL status
   - Per-document details with pass/fail per fact/QA
   - Threshold definitions
   - Recommendations based on results

5. **CI Workflow** (`.github/workflows/eval.yml`):
   - Runs on push to main and pull requests
   - Uses environment secrets for test credentials
   - Uploads report as artifact for review
   - Checks thresholds and exits with error code if failed

### Files Created

```
eval/golden/sample_nursing_topic.yaml
eval/run_eval.py
.github/workflows/eval.yml
docs/PHASE8.md
```

## Phase 7 — Study Modes, PWA and Night UX

**Goal:** Active recall and reliable use on a tired night with flaky network.

### Implemented

1. **Flashcards Page** (`web/app/d/[id]/study/page.tsx`):
   - Section-based flashcards with "Got it / Again" intervals
   - Spaced repetition (1, 3, 7 days)
   - "Due today" counts on library page

2. **Quick Quiz** (same page):
   - 5 multiple-choice questions from verified items
   - Wrong options from other verified values in document
   - No invented options

3. **Settings Page** (`web/app/settings/page.tsx`):
   - Theme toggle (dark/light)
   - Font scale control
   - Storage usage display
   - Delete document/account

4. **Library Page** (`web/app/page.tsx`):
   - Due cards count per document
   - Upload card
   - Document list with status

5. **Offline Banner** (`web/components/OfflineBanner.tsx`):
   - Shows when browser is offline
   - Indicates cached dashboard availability

6. **Keep-Alive Cron** (`.github/workflows/keepalive.yml`):
   - GitHub Actions schedule every 10 minutes during study hours (UTC 0-2, 15-19)
   - Pings worker `/health` to prevent sleep
   - Stays within 750 hours/month free tier limit

### Files Created

```
web/app/sw.ts
web/app/manifest.ts
web/app/d/[id]/study/page.tsx
web/app/settings/page.tsx
web/components/OfflineBanner.tsx
.github/workflows/keepalive.yml
```

### Files Modified

```
web/next.config.ts (wrapped with withSerwist)
web/package.json (added @serwist/turbopack dependencies)
```

## Phase 6 — Clinical RAG Q&A

**Goal:** Grounded Q&A with citations and refusal, with a free fallback provider.

### Implemented

1. **Keyword Search** (`worker/app/rag/retrieve.py`):
   - Full-Text Search using PostgreSQL's `tsquery`
   - Natural language query parsing with `websearch_to_tsquery`
   - Returns chunks with relevance rank

2. **Vector Search** (`worker/app/rag/retrieve.py`):
   - Cosine similarity search using pgvector
   - Embeds query with Gemini embedding model
   - Returns chunks with similarity scores

3. **Reciprocal Rank Fusion** (`worker/app/rag/retrieve.py`):
   - Combines keyword and vector results
   - Boosts items appearing in both lists
   - Uses RRF formula: `score = 1/(rank + k) + 1/(rank + k)`

4. **Answer Generation** (`worker/app/rag/answer.py`):
   - Calls Gemini or Groq with retrieved chunks
   - Generates answer bullets with page citations
   - Returns `not_found` when evidence is insufficient
   - Verifies each bullet's quote

5. **API Endpoint** (`worker/app/main.py`):
   - `POST /ask` endpoint for questions
   - Requires Supabase JWT authentication
   - Returns grounded answers with citations

### Files Created

```
worker/app/rag/__init__.py
worker/app/rag/retrieve.py
worker/app/rag/answer.py
```

### Files Modified

```
worker/app/main.py (added /ask endpoint with authentication)
worker/app/synth/flashcards.py (extended for DB insertion)
```

## Phase 5 — Topic Master Dashboard UI

**Goal:** A fast, scannable dashboard for a tired user.

### Implemented

1. **Main Dashboard** (`web/app/d/[id]/page.tsx`):
   - Header with document title, page count, high-yield toggle
   - Stats bar showing verified/partial counts
   - Section navigation (sticky chips on mobile, sidebar on desktop)
   - Collapsible sections with progress indicators

2. **Ask Page** (`web/app/d/[id]/ask/page.tsx`):
   - Suggested questions per section
   - Text input for custom questions
   - Answer bullets with page chips
   - Source snippet under each bullet
   - "Not found in this PDF" card

3. **Study Page** (`web/app/d/[id]/study/page.tsx`):
   - Flashcards by section
   - "Got it / Again" with intervals
   - Quick quiz (5 MCQs)
   - "Quick revise" high-yield mode

4. **PDF Viewer** (`web/app/d/[id]/pdf/page.tsx`):
   - react-pdf integration
   - Jump to page
   - Highlight quote region
   - Link from page chips

5. **Components** (`web/components/dashboard/`):
   - `SectionCard`: Collapsible section container
   - `ClinicalTable`: Horizontal scroll with sticky first column
   - `DosageSheet`: Drug, dose, route, frequency, max dose, nursing note
   - `LabTable`: Test, normal range, unit, significance
   - `RedFlagCallout`: Red callout with icon, bold sign, action
   - `MnemonicCard`: Source/Derived badge
   - `IntuitionCallout`: Dashed border, purple/amber color, mandatory label
   - `PageChip`: Clickable page reference
   - `SourceDrawer`: Quote, printed page vs PDF index, open in PDF button
   - `HighYieldToggle`: Filter to high-yield items only

### Files Created

```
web/app/d/[id]/page.tsx
web/app/d/[id]/ask/page.tsx
web/app/d/[id]/study/page.tsx
web/app/d/[id]/pdf/page.tsx
web/components/dashboard/SectionCard.tsx
web/components/dashboard/ClinicalTable.tsx
web/components/dashboard/DosageSheet.tsx
web/components/dashboard/LabTable.tsx
web/components/dashboard/RedFlagCallout.tsx
web/components/dashboard/MnemonicCard.tsx
web/components/dashboard/IntuitionCallout.tsx
web/components/dashboard/PageChip.tsx
web/components/dashboard/SourceDrawer.tsx
web/components/dashboard/HighYieldToggle.tsx
```

## Phase 4 — Synthesis + Verification

**Goal:** Produce verified dashboard items for every section.

### Implemented

1. **Verification Layer** (`worker/app/verify/`):
   - `normalize.py`: Text normalization (lowercase, unicode, remove hyphens)
   - `quotes.py`: Quote verification with fuzzy matching
   - `numbers.py`: Numeric fidelity check
   - `intuition.py`: Intuition rules enforcement
   - `status.py`: Status determination (verified/partial/failed/not_applicable)

2. **Synthesis Runner** (`worker/app/synth/runner.py`):
   - Section-by-section synthesis with Gemini
   - Structured JSON output with Pydantic schema
   - Batch processing with configurable pages per call
   - Resume from last completed section
   - Retry with backoff for rate limits

3. **Flashcard Generation** (`worker/app/synth/flashcards.py`):
   - Programmatic generation from verified items
   - Dosage cards, lab cards, red flag cards, mnemonic cards
   - Spaced repetition intervals (1, 3, 7 days)

### Files Created

```
worker/app/verify/__init__.py
worker/app/verify/normalize.py
worker/app/verify/quotes.py
worker/app/verify/numbers.py
worker/app/verify/intuition.py
worker/app/verify/status.py
worker/app/synth/runner.py
worker/app/synth/flashcards.py
```

### Files Modified

```
worker/app/main.py (added /ask endpoint with authentication)
worker/app/llm/usage.py (extended for flashcards)
supabase/migrations/20261221000002_full_schema.sql (added flashcards table)
```

## Phase 3 — Ingestion Worker on Render

**Goal:** The worker turns an uploaded PDF into pages, chunks, embeddings and an outline.

### Implemented

1. **Job Poller** (`worker/app/poller.py`):
   - Claims jobs with `SELECT ... FOR UPDATE SKIP LOCKED`
   - Marks as running, writes progress
   - Retries up to 3 times with exponential backoff
   - Marks failed with clear error message

2. **Ingestion Processor** (`worker/app/ingest/processor.py`):
   - Downloads PDF from Supabase Storage
   - Extracts text page by page
   - Detects scanned pages, uses OCR (Tesseract first, Gemini fallback)
   - Builds page map
   - Extracts tables with pdfplumber
   - Chunks at section boundaries or 1000 tokens
   - Embeds chunks in batches
   - Detects outline (TOC + headings)

3. **Embeddings** (`worker/app/ingest/embed.py`):
   - Batch embedding with Gemini model
   - Uses `output_dimensionality=768`
   - Updates database with vectors
   - Handles rate limits gracefully

4. **Rate Limiting** (`worker/app/llm/ratelimit.py`):
   - Token bucket from env `GEMINI_RPM`, `GEMINI_TPM`
   - Exponential backoff on 429 errors

5. **Usage Logging** (`worker/app/llm/usage.py`):
   - Logs tokens to `usage_log` table
   - Per-user daily budget guard

### Files Created

```
worker/app/poller.py
worker/app/ingest/__init__.py
worker/app/ingest/extract.py
worker/app/ingest/ocr.py
worker/app/ingest/pagemap.py
worker/app/ingest/tables.py
worker/app/ingest/chunk.py
worker/app/ingest/embed.py
worker/app/ingest/outline.py
worker/app/llm/ratelimit.py
worker/app/llm/usage.py
```

### Files Modified

```
worker/app/main.py (added job polling, ingestion endpoints)
worker/app/synth/flashcards.py (extended for DB insertion)
worker/app/db.py (extended with new methods)
supabase/migrations/20261221000002_full_schema.sql (added chunks, sections tables)
```

## Phase 2 — Database, Auth, Upload

**Goal:** A signed-in user can upload a PDF, see it in the library, and delete it.

### Implemented

1. **Full Database Schema** (`supabase/migrations/20261221000002_full_schema.sql`):
   - Documents, pages, chunks, sections tables
   - Dashboard items (key_points, tables, dosages, etc.)
   - Flashcards, conversations, messages
   - Jobs queue, usage_log
   - All RLS policies

2. **Upload Flow** (`web/app/page.tsx`):
   - Email/Gmail sign-in
   - Signed upload URL from Supabase
   - SHA-256 hash check in browser
   - Duplicate detection (same hash = reuse)
   - Progress tracking

3. **Library Page** (`web/app/page.tsx`):
   - Document list with status
   - Delete button (removes storage object + all rows)
   - Storage used display

### Files Created

```
supabase/migrations/20261221000002_full_schema.sql
web/app/login/page.tsx
web/components/upload/UploadCard.tsx
web/components/upload/ProgressTracker.tsx
```

### Files Modified

```
worker/app/db.py (added upload and delete methods)
web/app/page.tsx (library page with upload)
```

## Phase 1 — Parsing Spike

**Goal:** Prove text, OCR and table extraction on real nursing PDFs.

### Implemented

1. **Text Extraction** (`worker/app/ingest/extract.py`):
   - PyMuPDF page text extraction
   - Block order preservation
   - Image count and chars_per_page tracking

2. **OCR Pipeline** (`worker/app/ingest/ocr.py`):
   - Rasterize page at 200-300 DPI
   - Tesseract first (free, no quota)
   - Gemini vision fallback for poor quality
   - Quality measurement (word count, confidence)
   - Caching by (file hash, page)

3. **Page Map** (`worker/app/ingest/pagemap.py`):
   - Read printed page labels from header/footer
   - Fallback to null if absent

4. **Table Extraction** (`worker/app/ingest/tables.py`):
   - pdfplumber table rows
   - Confidence scoring
   - Route to vision if table not confident

### Files Created

```
worker/app/ingest/extract.py
worker/app/ingest/ocr.py
worker/app/ingest/pagemap.py
worker/app/ingest/tables.py
worker/app/ingest/spike.py (CLI script)
```

## Phase 0 — Skeleton, Keys and Free-Tier Baseline

**Goal:** Empty but deployable web app, worker and database.

### Implemented

1. **Web App** (`web/`):
   - Next.js 16 with App Router and Turbopack
   - TypeScript, Tailwind CSS, shadcn/ui
   - Dark mode default
   - Basic layout

2. **Worker** (`worker/`):
   - FastAPI on Python 3.12
   - Dockerfile for Render Free
   - `/health` endpoint
   - CORS configured

3. **Database** (`supabase/`):
   - Extensions: vector, pg_trgm
   - Private storage bucket
   - RLS policies

4. **LLM Smoke Test** (`worker/app/llm/smoke.py`):
   - Gemini text with JSON output
   - Embeddings with dimension check
   - Groq fallback test

### Files Created

```
web/ (create-next-app output)
worker/Dockerfile
worker/requirements.txt
worker/app/main.py
worker/app/llm/smoke.py
supabase/migrations/20261221000001_extensions.sql
```

## Phase 0-2 — Completed by User

As reported by the user, Phases 0-2 have been completed:
- Phase 0: Skeleton, keys, and free-tier baseline
- Phase 1: Parsing spike (text extraction, OCR, table detection)
- Phase 2: Database, auth, and upload
