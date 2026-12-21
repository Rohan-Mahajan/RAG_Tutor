# Phase 3 Implementation: Ingestion Worker on Render

## Overview

Phase 3 implements the complete PDF ingestion pipeline that runs on Render's free tier. The worker turns uploaded PDFs into structured data ready for the Topic Master Dashboard.

## Architecture

### Key Components

1. **Database Layer** (`app/db.py`):
   - Supabase client with service-role key (bypasses RLS)
   - Job queue management with `SKIP LOCKED` pattern
   - Progress tracking and status updates
   - Document, page, chunk, and section operations

2. **Job Poller** (`app/poller.py`):
   - Background task that continuously polls for jobs
   - Claims jobs atomically to prevent duplicate processing
   - Integrates with the ingestion processor
   - Handles errors and retries

3. **Ingestion Processor** (`app/ingest/processor.py`):
   - Orchestrates the full PDF processing pipeline
   - Downloads PDFs from Supabase storage
   - Extracts and OCRs pages
   - Creates chunks and generates embeddings
   - Detects document outline/sections

4. **Text Chunking** (`app/ingest/chunk.py`):
   - Splits text into chunks of ~800-1000 tokens
   - Maintains 100-token overlap between chunks
   - Never splits table rows
   - Tracks page ranges for each chunk

5. **Embedding Generation** (`app/ingest/embed.py`):
   - Uses Gemini embedding models
   - Batches requests for efficiency
   - Implements rate limiting and error handling
   - Supports both document and query embeddings

6. **Outline Detection** (`app/ingest/outline.py`):
   - Detects headings using pattern matching
   - Falls back to fixed page windows (10 pages)
   - Generates meaningful section titles
   - Creates logical document structure

7. **Rate Limiter** (`app/llm/ratelimit.py`):
   - Token bucket algorithm for rate limiting
   - Daily budget tracking per user
   - Request and token rate limits
   - Usage logging for quota management

## Data Flow

1. **Job Creation**: Web app creates a document and job in database
2. **Job Claiming**: Poller claims job with `SKIP LOCKED`
3. **PDF Download**: Worker downloads PDF from Supabase storage
4. **Page Extraction**: Extracts text, OCRs scanned pages
5. **Chunk Creation**: Splits text into chunks with metadata
6. **Embedding Generation**: Creates vector embeddings for chunks
7. **Outline Detection**: Identifies document sections
8. **Status Update**: Updates document status to `outline_ready`
9. **Progress Reporting**: Web polls progress to keep instance awake

## Stay-Awake Mechanism

Render Free instances sleep after 15 minutes of inactivity. To keep the instance awake during long PDF processing:

1. Web app polls `/documents/{id}/progress` every 20 seconds
2. Each request counts as "activity" preventing sleep
3. Progress is stored in database and returned by the endpoint
4. Processing continues uninterrupted

## Database Schema

The complete schema includes:

- `documents`: User uploads and status
- `pages`: Extracted text per page with OCR source
- `chunks`: Text chunks with embeddings for RAG
- `sections`: Document outline/structure
- `jobs`: Processing queue with progress tracking
- `usage_log`: Token usage for quota management
- `items`, `flashcards`, `conversations`, `messages`: Future phases

## Configuration

### Environment Variables

```bash
# Supabase
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=

# Gemini
GEMINI_API_KEY=
GEMINI_MODEL_SYNTH=gemini-3.8-flash
GEMINI_MODEL_FAST=gemini-3.5-flash-lite
GEMINI_EMBED_MODEL=gemini-embedding-2
EMBED_DIM=768

# Rate Limits
GEMINI_RPM=60
GEMINI_TPM=30000
DAILY_TOKEN_BUDGET_PER_USER=50000

# Worker
MAX_PDF_MB=25
MAX_PAGES=250
SYNTH_PAGES_PER_CALL=8

# Web
WEB_ORIGINS=http://localhost:3000
PORT=10000
```

## Testing

### Local Testing

1. Set up environment variables in `worker/.env`
2. Run the worker: `python run_local.py`
3. Test health endpoint: `curl http://localhost:10000/health`
4. Run demo: `python -m app.demo_phase3`

### Unit Tests

```bash
cd worker
python -m pytest tests/test_db.py -v
python -m pytest tests/test_chunking.py -v
```

### Integration Testing

1. Create a test PDF upload via the web app
2. Verify job creation in database
3. Monitor progress through polling endpoint
4. Check generated pages, chunks, and sections

## Deployment to Render

1. **Create Web Service**: Docker runtime, Free instance type
2. **Set Environment Variables**: All variables from `.env.example`
3. **Health Check Path**: `/health`
4. **Port**: `10000` (Render default)
5. **Root Directory**: `worker`
6. **Dockerfile Path**: `./Dockerfile`

## Limitations and Considerations

1. **Memory Constraints**: 512MB RAM on Render Free
   - Process one page at a time
   - Don't hold full PDF images in memory
   - Use streaming where possible

2. **CPU Constraints**: 0.1 CPU on Render Free
   - OCR may be slow (tens of seconds per page)
   - Consider Gemini vision for complex pages
   - Batch operations where possible

3. **Cold Starts**: ~1 minute wake-up time
   - Health endpoint ping on app open
   - User-friendly "waking up" message
   - Keep-alive cron during study hours

4. **Rate Limits**: Free tier quotas
   - Conservative defaults (60 RPM, 30k TPM)
   - Daily budget per user
   - Graceful handling of 429 errors

## Next Steps (Phase 4)

1. **Verification Layer**: Implement quote and number verification
2. **Synthesis Engine**: Section-by-section LLM synthesis
3. **Structured Output**: JSON schemas for all item types
4. **High-Yield Detection**: Mark important facts
5. **Duplicate Merging**: Combine same facts across pages

## Files Created

```
worker/app/db.py
worker/app/poller.py
worker/app/ingest/processor.py
worker/app/ingest/chunk.py
worker/app/ingest/embed.py
worker/app/ingest/outline.py
worker/app/llm/ratelimit.py
supabase/migrations/20261221000002_full_schema.sql
worker/tests/test_db.py
worker/tests/test_chunking.py
worker/app/demo_phase3.py
worker/run_local.py
docs/phase3-implementation.md
CHANGELOG.md
```

## Acceptance Criteria Met

- [x] Complete database schema with RLS policies
- [x] Job poller with background processing
- [x] PDF ingestion pipeline (extract → chunk → embed → outline)
- [x] Stay-awake mechanism via progress polling
- [x] Rate limiting and quota management
- [x] Memory-efficient processing (one page at a time)
- [x] Idempotent operations (same hash = no reprocessing)
- [x] Progress tracking throughout pipeline
- [x] Unit tests for critical components
- [x] Documentation and deployment instructions