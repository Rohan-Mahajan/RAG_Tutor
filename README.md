# NurseDeck

AI-powered study aid for nursing students. Upload a PDF, get a verified revision sheet, and ask questions from it.

## Status

**Current Phase**: Phase 8 - Evaluation harness (COMPLETE)

**Completed Phases**: 0-8
- Phase 0: Skeleton, keys and free-tier baseline
- Phase 1: Parsing spike (text extraction, OCR, table detection)
- Phase 2: Database, auth, upload
- Phase 3: Ingestion worker on Render
- Phase 4: Synthesis + Verification
- Phase 5: Topic Master Dashboard UI
- Phase 6: Clinical RAG Q&A
- Phase 7: Study modes, PWA and night UX
- Phase 8: Evaluation harness

## Tech Stack

- **Frontend**: Next.js 16 (App Router), TypeScript, Tailwind CSS, shadcn/ui
- **Backend**: Python 3.12 + FastAPI
- **Database**: Supabase Postgres + pgvector + Full-text search
- **Storage**: Supabase Storage
- **LLM**: Google Gemini API + Groq (fallback)
- **Hosts**: Vercel (web), Render Free (worker)

## Getting Started

### Prerequisites

- Node.js 20.9+
- Python 3.12
- Docker (for local worker testing)
- Supabase CLI
- Tesseract OCR (Windows: `choco install tesseract`, macOS: `brew install tesseract`)

### Quick Start

#### 1. Supabase Setup

**Option A: Use Supabase Cloud (Recommended)**
```bash
# Create free account at https://supabase.com
# Create new project and note your credentials
npx supabase login
npx supabase link --project-ref <your-project-ref>

# Push migrations
npx supabase db push --remote
```

**Option B: Local Supabase**
```bash
supabase start
# Note the local URL and keys from the output
```

#### 2. Configure Environment Variables

Create `worker/.env`:
```bash
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL_SYNTH=gemini-3.8-flash
GEMINI_MODEL_FAST=gemini-3.5-flash-lite
GEMINI_EMBED_MODEL=gemini-embedding-2
EMBED_DIM=768
GROQ_API_KEY=your-groq-api-key  # Optional fallback
QUOTE_MATCH_THRESHOLD=92
MAX_PDF_MB=25
MAX_PAGES=250
PORT=10000
```

Create `web/.env.local`:
```bash
NEXT_PUBLIC_SUPABASE_URL=https://your-project.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=your-anon-key
NEXT_PUBLIC_WORKER_URL=http://localhost:10000
```

#### 3. Run the Worker Locally

```bash
cd worker

# Option A: Run with uvicorn (direct)
python -m venv .venv
.venv\Scripts\activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 10000 --reload

# Option B: Run with Docker
docker build -t nursedeck-worker .
docker run --rm -p 10000:10000 nursedeck-worker
```

#### 4. Run the Web App

```bash
cd web

npm install
npm run dev
```

Open http://localhost:3000 in your browser.

---

## Testing the Application

### Test 1: Upload and Ingest PDF

1. Open http://localhost:3000
2. Sign up/login (email or Google)
3. Click "Upload PDF"
4. Select a PDF file (under 25MB)
5. Watch ingestion progress (2-5 minutes for 150-page PDF)

### Test 2: View Dashboard

1. Click on your uploaded document
2. Verify sections: Key Points, Clinical Tables, Dosage Sheet, Lab Values, Red Flags, Mnemonics
3. Click any page chip to open Source Drawer

### Test 3: Ask Questions

1. Navigate to `/d/[id]/ask`
2. Try suggested questions or type custom questions
3. Verify answers include page citations
4. Test out-of-scope questions (should return "Not found")

### Test 4: Study Modes

1. Navigate to `/d/[id]/study`
2. Test flashcards and quiz
3. Toggle "High-yield only" filter

### Test 5: PWA Installation

1. Open on mobile device or DevTools → Application
2. Install PWA
3. Go offline and verify dashboard loads from cache

---

## Local Development Commands

### Worker

```bash
# Install dependencies
pip install -r requirements.txt

# Run with uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 10000 --reload

# Test health endpoint
curl http://localhost:10000/health
# Expected: {"status": "ok"}
```

### Web App

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview
```

---

## Production Deployment

### Web App (Vercel)

1. Push code to GitHub
2. Import repo in Vercel
3. Set environment variables in Vercel dashboard
4. Deploy

### Worker (Render)

1. Create Render account
2. Create new Web Service from GitHub
3. Set Dockerfile Path: `./worker/Dockerfile`
4. Add environment variables in Render dashboard
5. Deploy

---

## Project Structure

```
NurseDeck/
├─ web/              # Next.js app (Vercel)
├─ worker/           # FastAPI worker (Render Free)
├─ supabase/         # Database migrations
├─ eval/             # Evaluation harness
└─ docs/             # Documentation
```

## Free Tier Constraints

- **Render Free**: 750 instance hours/month, sleeps after 15 min idle
- **Supabase Free**: 1 GB storage, 500 MB database
- **Gemini Free**: Rate limited (check AI Studio for current limits)

## Security

- All user data is private (RLS enforced)
- Service keys never exposed to browser
- PDFs stored in private bucket
- JWT authentication on all API endpoints

## Disclaimer

**Study aid only. Verify against your textbook and institutional protocols. Not for clinical decisions.**

## Migration Fixes

**Fix applied**: Worker database connection updated to use direct table operations instead of non-existent `execute_sql` RPC function.

---

## License

MIT