# NurseDeck Design Decisions

This document records key decisions made during development.

## Phase 0 Decisions

### Tech Stack

**Decision**: Use Next.js 16 (App Router) for web frontend

**Reason**: 
- Built-in Turbopack for fast development
- App Router for better routing and data fetching
- Strong TypeScript support
- Easy PWA implementation with Serwist

### Worker Runtime

**Decision**: Python 3.12 + FastAPI on Render Free

**Reason**:
- Heavy PDF work needs a real server, not serverless
- Render Free is sufficient for pilot
- Python has excellent PDF processing libraries (PyMuPDF, pdfplumber)

### Embedding Model

**Decision**: Gemini embedding model with 768 dimensions

**Reason**:
- Free tier available
- Adequate for RAG
- Smaller dimension = faster search
- Consistent with Gemini text models

## Phase 3 Decisions

### Job Queue

**Decision**: Use Postgres `jobs` table with `SKIP LOCKED`

**Reason**:
- No Redis needed (saves cost)
- Atomic job claiming
- Retry with backoff
- Simple and free

### Stay-Awake Mechanism

**Decision**: Web polls `/documents/{id}/progress` every 20 seconds

**Reason**:
- No need for WebSockets (Realtime has limits)
- Polling keeps instance awake
- 20 seconds is a good balance between responsiveness and cost
- Simple to implement

### Memory Management

**Decision**: Process one page at a time, never hold full PDF

**Reason**:
- Render Free has only 512 MB RAM
- Prevents OOM errors
- Cleaner code structure

## Phase 4 Decisions

### Quote Verification Threshold

**Decision**: 92% fuzzy match threshold

**Reason**:
- High enough to prevent false positives
- Low enough to catch variations in formatting
- Can be adjusted via `QUOTE_MATCH_THRESHOLD` env var

### Intuition Rules

**Decision**: Reject if contains any digits, units, or drug names

**Reason**:
- Simple rule that prevents most violations
- AI analogies should be memory aids, not facts
- Enforcement in code prevents UI issues

### Synthesis Batch Size

**Decision**: 8 pages per Gemini call

**Reason**:
- Balances context window vs API calls
- 8 pages = ~1000-2000 tokens per batch
- Allows for 150-page PDF in reasonable time

## Phase 5 Decisions

### Dark Mode Default

**Decision**: Dark mode by default

**Reason**:
- Better for low-light studying
- Reduces eye strain
- Popular with students

### Section Organization

**Decision**: Collapsible sections by default

**Reason**:
- Long documents can have many sections
- Collapsible keeps UI clean
- User can expand what they need

### Intuition Callout

**Decision**: Distinct amber border, dashed border style

**Reason**:
- Visually distinct from clinical facts
- Clear that it's not for exam quoting
- Different from "Check source" warnings

## Phase 6 Decisions

### Hybrid Retrieval

**Decision**: Keyword + vector search with RRF

**Reason**:
- Keyword search is fast and precise
- Vector search finds semantic matches
- RRF combines them optimally
- Better than either alone

### Answer Verification

**Decision**: Verify each bullet's quote exists on cited page

**Reason**:
- Prevents hallucinations
- Maintains trust in system
- Failed bullets result in "not found"

### LLM Fallback

**Decision**: Gemini primary, Groq as fallback

**Reason**:
- Gemini has better structured output
- Groq doesn't train on inputs (privacy)
- Groq is faster on free tier

## Phase 7 Decisions

### PWA Framework

**Decision**: Serwist on Turbopack (not next-pwa)

**Reason**:
- next-pwa is unmaintained
- Serwist is actively maintained
- Works with Turbopack
- Supports offline functionality

### Flashcard Storage

**Decision**: Store flashcards in database, not just in UI state

**Reason**:
- Can be accessed across sessions
- SRS intervals are preserved
- Can be regenerated if needed
- Better for reliability

## Open Questions

### 1. Realtime vs Polling

**Question**: Should we use Supabase Realtime or polling for progress updates?

**Decision**: Use polling as default, Realtime if reliable on free tier

**Rationale**: Realtime has limits on free tier, polling is more reliable

### 2. Embedding Dimension

**Question**: Should we use 768, 1536, or 3072 dimensions?

**Decision**: 768 dimensions

**Rationale**: Good balance of quality and performance, sufficient for MVP

### 3. PDF Storage

**Question**: Should we store PDFs in Supabase Storage or another service?

**Decision**: Supabase Storage (1 GB limit for pilot)

**Rationale**: Integrated with auth and database, sufficient for pilot

## Migration Notes

### v0.3 to v0.6

- Added `/ask` endpoint with authentication
- RAG module with hybrid retrieval
- Verification on answer bullets

### v0.1 to v0.3

- Phase 3: Ingestion worker
- Job poller with background processing
- PDF download and processing

### v0.0 to v0.1

- Phase 2: Database and auth
- Complete schema with RLS
- Upload functionality