# NurseDeck Changelog

## Phase 3 - Ingestion worker on Render (Current)

**Goal:** The worker turns an uploaded PDF into pages, chunks, embeddings and an outline, and stays awake for the whole job.

### Implemented

1. **Complete database schema** (`supabase/migrations/20261221000002_full_schema.sql`):
   - All tables from Section 10 of the spec
   - Row Level Security (RLS) policies for owner-only access
   - Proper indexes for vector search and full-text search

2. **Worker database layer** (`worker/app/db.py`):
   - Supabase client with service-role key
   - Job claiming with `SKIP LOCKED` pattern
   - Progress tracking and job status updates
   - Document, page, chunk, and section operations

3. **Job poller system** (`worker/app/poller.py`):
   - Background task that polls for jobs
   - Job claiming and processing
   - Error handling and retry logic
   - Integration with ingest processor

4. **PDF ingestion processor** (`worker/app/ingest/processor.py`):
   - Complete ingestion pipeline
   - Page extraction and OCR integration
   - Chunk creation and embedding generation
   - Outline/section detection
   - Progress reporting throughout

5. **Text chunking module** (`worker/app/ingest/chunk.py`):
   - Smart chunking with 800-1000 token targets
   - 100-token overlap between chunks
   - Table row preservation logic
   - Page range metadata tracking

6. **Embedding generation** (`worker/app/ingest/embed.py`):
   - Gemini embedding model integration
   - Batch processing for efficiency
   - Rate limiting and error handling
   - Query embedding support

7. **Outline detection** (`worker/app/ingest/outline.py`):
   - Heading detection algorithms
   - Fallback to fixed page windows
   - Section title generation

8. **Rate limiting system** (`worker/app/llm/ratelimit.py`):
   - Token bucket algorithm implementation
   - Daily budget tracking
   - Request and token rate limiting
   - Usage logging

9. **Updated main API** (`worker/app/main.py`):
   - Startup/shutdown event handlers
   - Progress polling endpoint
   - Health checks
   - Job poller integration

### Key Features

- **Stay-awake mechanism**: Web app polls `/documents/{id}/progress` every 20 seconds to keep Render instance awake during processing
- **Resumable processing**: Jobs can be resumed if interrupted
- **Memory efficient**: Processes one page at a time, avoids holding full PDF in memory
- **Idempotent operations**: Same file hash = no reprocessing
- **Progress tracking**: Real-time progress updates via database
- **Rate limiting**: Protects against API quota exhaustion

### Technical Decisions

1. **Database transactions**: Using Supabase REST API which doesn't support traditional transactions; relying on atomic operations
2. **Chunking strategy**: 800-1000 tokens with 100-token overlap, never splits table rows
3. **Outline detection**: Heading detection first, fallback to 10-page windows
4. **Embedding dimension**: Using 768 dimensions as specified in EMBED_DIM environment variable
5. **Rate limiting**: Conservative defaults (60 RPM, 30k TPM) that can be adjusted via environment

### Files Created

```
worker/app/db.py
worker/app/poller.py
worker/app/ingest/processor.py
worker/app/ingest/chunk.py
worker/app/ingest/embed.py
worker/app/ingest/outline.py
worker/app/llm/ratelimit.py
supabase/migrations/20261221000002_full_schema.sql
CHANGELOG.md
```

### Files Modified

```
worker/app/main.py (extended with Phase 3 functionality)
```

### Next Steps (Phase 4)

1. Implement verification layer with unit tests
2. Create synthesis engine with structured JSON output
3. Integrate Gemini for section-by-section synthesis
4. Add verification of quotes and numbers
5. Implement high-yield marking and duplicate merging

### Notes

- PDF download from Supabase storage is currently mocked for testing
- Actual Supabase storage integration needs to be implemented
- Some error handling needs more robust implementation
- Testing with real PDFs is required
- Cold start handling needs to be verified with actual Render deployment