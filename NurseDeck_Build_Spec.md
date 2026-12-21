# NurseDeck — Build Specification

> **Audience:** An AI coding agent (Antigravity) that will build this application end to end.
> **How to use this file:** Read the whole document first. Then execute the phases in Section 14 in order. Do not skip ahead. Each phase has acceptance criteria that must pass before starting the next one.

---

## Table of Contents

1. Idea in One Paragraph
2. Problem Statement
3. Target Users
4. Solution Overview
5. Non-Negotiable Product Principles
6. Scope (MVP vs Not Now)
7. Tech Stack
8. System Architecture (diagrams)
9. Core Workflows
10. Data Model (SQL)
11. Structured Output Schemas and Prompts
12. Verification Layer (the trust engine)
13. API Surface and Project Structure
14. Development Phases (step by step)
15. Testing and Evaluation Plan
16. Free-Tier Constraints and Mitigations
17. Security, Privacy, Legal
18. Risks and Open Questions
19. Definition of Done
20. Instructions to the Building Agent

---

## 1. Idea in One Paragraph

**NurseDeck** is a responsive web app for final-year nursing students. A student uploads a dense topic PDF (120–200 pages). The system does the heavy reading **once, at upload time**, and produces a **Topic Master Dashboard**: scannable clinical tables, drug-dosage cheat sheets, red-flag callouts, lab-value tables, and high-yield mnemonics, every fact linked to its **exact PDF page and verbatim source quote**. A **Clinical RAG Q&A engine** answers follow-up questions strictly from that PDF and says "Not found in this PDF" instead of guessing. AI-made analogies live in a visually separate callout labeled **"Memory Story / Intuition — Do Not Quote in Exam"**.

The student never faces an empty chat box. They open the app, tired after a 10-hour shift, and the structured material is already there.

## 2. Problem Statement

Final-year nursing students work 8–10 hour hospital internship shifts while preparing for board or university exams. They suffer severe cognitive fatigue. They study from dense, topic-specific PDFs (120–200 pages per module) and have neither the time nor the energy to manually read, structure, and synthesize that material late at night.

Existing generic chatbots fail them because:

- An empty prompt box demands effort (writing good prompts) from the person with the least energy.
- Generic answers can be hallucinated, and a wrong dose or lab value is costly in an exam and dangerous as a habit.
- Output is long narrative text rather than scannable clinical material.
- There is no easy way to verify a claim against the source.

## 3. Target Users

**Primary persona: "Priya", final-year nursing intern**

- Works 8–10 hour hospital shifts, studies between 10 pm and 1 am on her phone, often one-handed.
- Has 5–15 module PDFs, each 120–200 pages, some scanned or with complex tables.
- Needs: fast revision, exact doses and lab values, red flags, mnemonics, and confidence that facts match her textbook.
- Does not want: to write prompts, read long paragraphs, or double-check everything by hand.

**Pilot size:** 3–10 users. Free-tier infrastructure is acceptable for this.

## 4. Solution Overview

| Component | What it does |
|---|---|
| **Upload + Ingestion Pipeline** | Accepts a PDF, extracts text page by page, OCRs scanned pages, builds a page map, chunks and indexes the content. |
| **Synthesis Engine** | Runs section by section (map-reduce) with Gemini using strict JSON schemas. Produces tables, dosages, lab values, red flags, mnemonics, key points. Every item carries `page` and `verbatim_quote`. |
| **Verification Layer** | Programmatically checks every quote exists on the cited page and every number in the output exists in the quote. Failing items are hidden or flagged. |
| **Topic Master Dashboard** | Deterministic renderer of verified JSON into scannable cards, tables, and callouts. Includes a "High-yield only" toggle and a source drawer. |
| **Clinical RAG Q&A** | Hybrid retrieval (keyword + vector) over the PDF. Answers only from retrieved text, with quotes and pages. Refuses when evidence is weak. |
| **Study Modes** | Flashcards and quick quiz generated from verified facts only (active recall, not passive reading). |
| **PWA / Night UX** | Dark mode by default, large tap targets, installable, caches the last dashboards for flaky hospital Wi-Fi. |

## 5. Non-Negotiable Product Principles

These override convenience. If a task conflicts with a principle, the principle wins.

1. **Verifiable by design, not "zero hallucination".** Never claim zero hallucination in the UI or docs. The system guarantees that every displayed clinical fact has a **mechanically verified** page and quote, and unverified items are not shown as facts.
2. **Source tiers must be visible.** Every item is one of:
   - `SOURCE`: directly from the PDF, with page and quote.
   - `DERIVED`: a synthesis (e.g., a comparison table) built only from SOURCE items; it lists the pages it used.
   - `INTUITION`: an AI analogy or memory story, uncited, shown only inside the special callout.
3. **Intuition cannot introduce facts.** An INTUITION item must not contain any number, dose, unit, threshold, or drug name that is not present in the SOURCE items of the same section. Enforced in code (Section 12).
4. **Refuse over guess.** If retrieval confidence is low or verification fails, the Q&A says: *"Not found in this PDF."* It never falls back to the model's general knowledge.
5. **Signal over noise.** Prefer tables, bullets, callouts, and mnemonics to paragraphs. No paragraph in the dashboard longer than 3 lines.
6. **Exam prep, not clinical decision support.** A permanent disclaimer is shown: *"Study aid only. Verify against your textbook and institutional protocols. Not for clinical decisions."*
7. **Tired-user UX.** Zero prompt-writing needed to get value. Dark mode default. Tap targets at least 44px. One-handed navigation.

## 6. Scope

### MVP (build this)

- Email/Google sign-in
- PDF upload (up to the configured size limit), per-user private storage
- Ingestion: text extraction, scanned-page detection and OCR, page map, chunking, embeddings
- Synthesis into the Topic Master Dashboard with verification
- Source drawer showing the quote and an in-app PDF page view
- Clinical RAG Q&A with citations and refusal
- Flashcards and quick quiz from verified items
- "High-yield only" toggle
- PWA install, dark mode
- Evaluation harness with a golden test set
- Usage and token quota tracker

### Not now

- Sharing documents between users, social features
- Native mobile apps
- Payments
- Support for non-PDF inputs (DOCX, images, video)
- Multi-document cross-search (Q&A is scoped to one PDF in MVP)
- Any use of uploaded content for model training

## 7. Tech Stack

**Rule: use only free tiers. Verify current limits before depending on them (Section 16). Make every model name and limit an environment variable.**

| Layer | Choice | Why |
|---|---|---|
| Frontend | **Next.js (App Router) + TypeScript + Tailwind CSS + shadcn/ui** | Fast responsive UI, easy PWA, deploys to Vercel |
| Frontend hosting | **Vercel (Hobby)** | Free, simple. Note: no long-running jobs here |
| Auth | **Supabase Auth** | Email + Google, integrates with RLS |
| Database | **Supabase Postgres + pgvector + Postgres full-text search** | One store for relational data, vectors, and keyword search |
| File storage | **Supabase Storage** (private bucket) | Signed uploads, per-user folders |
| Realtime progress | **Supabase Realtime** (or polling fallback) | Live ingestion progress |
| Worker / backend | **Python 3.12 + FastAPI** in Docker, hosted on **Render Free** (Web Service, Docker runtime) | Heavy PDF work and long jobs need a real server, not serverless. Render Free sleeps after 15 min idle; Hugging Face Spaces Docker needs PRO |
| PDF parsing | **PyMuPDF (`pymupdf`)** for text, blocks, page images; **pdfplumber** as a table-extraction helper | Strong text and layout extraction |
| OCR | **Tesseract** (`tesseract-ocr` + `pytesseract`, free, no quota) first; **Gemini vision** only when Tesseract is poor | Handles scanned pages. Tesseract first saves Gemini quota |
| LLM | **Google Gemini API (free tier)** via the **`google-genai`** SDK (`from google import genai`); model names in env vars. **Groq** (`groq` SDK, `openai/gpt-oss-20b` or `120b`) as fallback | Long context, structured JSON output. Primary free tier may use content to improve Google products; Groq does not train on inputs |
| Embeddings | **Gemini embedding model** via `GEMINI_EMBED_MODEL` (`gemini-embedding-2` or `gemini-embedding-001`), `output_dimensionality=768` | Free tier, adequate for RAG. Set `EMBED_DIM=768` |
| Fuzzy matching | **rapidfuzz** | Quote verification |
| Job queue | **Postgres `jobs` table polled by the worker** (`SELECT ... FOR UPDATE SKIP LOCKED`) | No Redis needed, free |
| PDF viewer (in-app) | **react-pdf (pdf.js)** | Jump to a page, highlight region/quote |
| Validation | **Zod** (frontend), **Pydantic** (worker) | Strict schemas on both sides |
| Testing | **Vitest + Playwright** (web), **pytest** (worker) | Unit and e2e |
| CI | **GitHub Actions** (free) | Lint, test, eval smoke test |

## 8. System Architecture

### 8.1 High-level component diagram

```mermaid
flowchart LR
    subgraph Client["Client (PWA, Next.js on Vercel)"]
        UI[Dashboard UI]
        QA[Q&A Chat UI]
        SD[Source Drawer + PDF Viewer]
        FC[Flashcards / Quiz]
    end

    subgraph Supabase["Supabase (Free)"]
        AUTH[Auth]
        DB[(Postgres + pgvector + FTS)]
        STO[(Storage: private PDFs)]
        RT[Realtime]
    end

    subgraph Worker["Worker API (FastAPI on Render Free)"]
        POLL[Job Poller]
        ING[Ingestion: PyMuPDF + OCR]
        SYN[Synthesis Engine]
        VER[Verification Layer]
        RAG[RAG Service]
    end

    GEM[[Google Gemini API]]

    UI -->|signed upload| STO
    UI -->|create document + job| DB
    UI <-->|session| AUTH
    RT -->|progress events| UI
    POLL -->|claim job| DB
    ING -->|download PDF| STO
    ING -->|pages, chunks, embeddings| DB
    ING -->|OCR scanned pages / embeddings| GEM
    SYN -->|section prompts, JSON schema| GEM
    SYN --> VER
    VER -->|verified items| DB
    QA -->|question| RAG
    RAG -->|hybrid search| DB
    RAG -->|grounded answer| GEM
    RAG --> VER
    DB --> UI
    SD --> STO
    FC --> DB
```

### 8.2 ASCII fallback (for viewers without Mermaid)

```
[Browser PWA / Vercel]
   | upload (signed URL)            | read dashboard / chat
   v                                v
[Supabase Storage] <---------> [Supabase Postgres (relational + pgvector + FTS)] <---> [Supabase Auth]
                                    ^      ^
        job row created             |      | verified items, chunks, embeddings
                                    |      |
                         [Worker: FastAPI on Render Free]
                          1 poll jobs
                          2 PyMuPDF extract + scanned detect + OCR
                          3 page map, chunk, embed
                          4 outline detect
                          5 per-section synthesis -> JSON
                          6 verify quotes + numbers
                          7 persist, emit progress
                                    |
                                    v
                            [Google Gemini API]
```

### 8.3 Ingestion pipeline (detailed)

```mermaid
flowchart TD
    A[PDF uploaded to Storage] --> B[Create document + job: status=queued]
    B --> C[Worker claims job]
    C --> D[Compute SHA-256; if already processed for this user, reuse]
    D --> E[Extract text per page with PyMuPDF]
    E --> F{Page has enough text?}
    F -- No --> G[Rasterize page -> Gemini OCR]
    F -- Yes --> H[Keep text]
    G --> H
    H --> I[Build page map: pdf_index <-> printed page label]
    I --> J[Extract tables with pdfplumber, keep as structured blocks]
    J --> K[Chunk by section/heading with page range metadata]
    K --> L[Embed chunks + build tsvector]
    L --> M[Detect outline: TOC + headings -> sections]
    M --> N[Emit outline to UI: status=outline_ready]
    N --> O[For each section: synthesis call -> JSON]
    O --> P[Verify quotes + numbers + tier rules]
    P --> Q[Persist verified/flagged items]
    Q --> R[Emit section_done event]
    R --> S{More sections?}
    S -- Yes --> O
    S -- No --> T[Generate flashcards from verified items]
    T --> U[status=ready, notify user]
```

### 8.4 RAG Q&A sequence

```mermaid
sequenceDiagram
    participant U as Student
    participant W as Web App
    participant R as Worker /ask
    participant D as Postgres
    participant G as Gemini
    U->>W: Tap suggested question / type question
    W->>R: POST /ask {document_id, question}
    R->>D: Keyword search (FTS) top 20
    R->>D: Vector search top 20
    R->>R: Reciprocal Rank Fusion -> top 6 chunks
    alt Best score below threshold
        R-->>W: {not_found: true}
        W-->>U: "Not found in this PDF"
    else Enough evidence
        R->>G: Prompt with ONLY the 6 chunks + JSON schema
        G-->>R: {bullets:[{text,page,quote}]}
        R->>R: Verify each quote exists on cited page, numbers match
        R-->>W: Verified bullets + dropped count
        W-->>U: Answer with page chips + source snippets
    end
```

### 8.5 Data flow for the Source Drawer

Tapping any page chip (e.g., `p. 47`) opens a bottom sheet with: the verbatim quote, the page label vs. PDF index, and a button "Open page in PDF" which loads the stored PDF at that page in react-pdf.

## 9. Core Workflows

### 9.1 Upload and dashboard generation

1. Student signs in and taps **Upload PDF**.
2. Client validates type and size, requests a signed upload URL, uploads directly to Supabase Storage.
3. Client inserts a `documents` row and a `jobs` row (`type=ingest`).
4. Worker claims the job, runs ingestion, emits progress through the `jobs.progress` column (Realtime pushes to the client).
5. When the outline is ready, the UI shows section skeletons immediately.
6. Each section fills in as its synthesis completes.
7. When all sections finish, status becomes `ready`; the UI shows a toast and (optionally) a browser notification.

### 9.2 Reading the dashboard

- Top: document title, page count, "Verified X of Y facts", High-yield toggle.
- Sections (collapsible), each with tabs or stacked blocks:
  - **Key Points** (max 8 bullets)
  - **Clinical Tables**
  - **Drug Dosage Cheat Sheet**
  - **Normal Lab Values**
  - **Red Flags** (red callout)
  - **Mnemonics** (labeled by tier)
  - **Memory Story / Intuition — Do Not Quote in Exam** (distinct purple/amber callout, hatched border, uncited)
- Every SOURCE/DERIVED item shows a page chip. Tap to open the Source Drawer.
- Flagged items (verification partial) show a warning chip "Check source" and link to the page.

### 9.3 Asking a follow-up question

1. Student opens the **Ask** tab. Suggested questions are pre-generated per section (e.g., "Contraindications of X?").
2. Student taps one or types a question.
3. Answer returns as bullets with page chips. If not found, show a calm "Not found in this PDF" card with a button "Search keyword in PDF".

### 9.4 Study mode

1. Student taps **Quiz me** on a section.
2. App serves flashcards (front: prompt, back: verified fact + page chip). Self-rated "Got it / Again" (simple spaced-repetition: next due times 1d, 3d, 7d).
3. Cards are generated only from verified items.

### 9.5 Failure handling

| Failure | Behavior |
|---|---|
| Gemini rate limit (429) | Exponential backoff, resume from the last completed section (idempotent), show "Waiting for free quota, will resume" |
| Scanned page OCR fails | Mark the page `ocr_failed`; items depending on it are not generated; show in a "Pages we couldn't read" list |
| Worker cold start (free host sleeping) | Client shows "Waking up the server (up to ~1 min)" and retries |
| Verification fails for an item | Store with `verification_status='failed'`, hide from the dashboard by default, count in stats |
| Duplicate upload (same hash) | Reuse existing processed results; no new LLM calls |

## 10. Data Model (SQL)

Run as Supabase migrations. Enable extensions first.

```sql
create extension if not exists vector;
create extension if not exists pg_trgm;

-- Documents
create table documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  storage_path text not null,
  file_sha256 text not null,
  page_count int,
  status text not null default 'uploaded'
    check (status in ('uploaded','queued','processing','outline_ready','ready','failed')),
  error text,
  stats jsonb default '{}'::jsonb,       -- verified/failed counts, tokens used
  created_at timestamptz default now(),
  unique (user_id, file_sha256)
);

-- Pages (raw text per page + page map)
create table pages (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  pdf_index int not null,                 -- 1-based index in the PDF file
  printed_label text,                     -- e.g. "47" or "xii"; nullable
  text text not null,
  text_source text not null default 'native' check (text_source in ('native','ocr_tesseract','ocr_gemini')),
  ocr_failed boolean default false,
  unique (document_id, pdf_index)
);

-- Chunks for RAG
create table chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  section_id uuid,
  page_start int not null,
  page_end int not null,
  content text not null,
  embedding vector(768),                  -- set to the embedding model's dimension
  tsv tsvector generated always as (to_tsvector('english', content)) stored
);
create index chunks_tsv_idx on chunks using gin (tsv);
create index chunks_vec_idx on chunks using hnsw (embedding vector_cosine_ops);

-- Sections (outline)
create table sections (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  ordinal int not null,
  title text not null,
  page_start int not null,
  page_end int not null,
  status text not null default 'pending'
    check (status in ('pending','processing','done','failed')),
  unique (document_id, ordinal)
);

-- Dashboard items
create table items (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  section_id uuid not null references sections(id) on delete cascade,
  kind text not null check (kind in
    ('key_point','table','dosage','lab_value','red_flag','mnemonic','intuition','suggested_question')),
  tier text not null check (tier in ('source','derived','intuition')),
  high_yield boolean default false,
  payload jsonb not null,                 -- kind-specific structure (Section 11)
  citations jsonb not null default '[]',  -- [{page_pdf, page_label, quote}]
  verification_status text not null default 'pending'
    check (verification_status in ('pending','verified','partial','failed','not_applicable')),
  verification_detail jsonb default '{}'::jsonb,
  ordinal int default 0
);
create index items_doc_idx on items(document_id, section_id, kind);

-- Flashcards
create table flashcards (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  item_id uuid references items(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  front text not null,
  back text not null,
  page_pdf int,
  due_at timestamptz default now(),
  interval_days int default 0
);

-- Q&A history
create table conversations (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  created_at timestamptz default now()
);
create table messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references conversations(id) on delete cascade,
  role text not null check (role in ('user','assistant')),
  content jsonb not null,                 -- assistant: verified bullets or {not_found:true}
  created_at timestamptz default now()
);

-- Job queue
create table jobs (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references documents(id) on delete cascade,
  type text not null check (type in ('ingest','synthesize_section','flashcards')),
  status text not null default 'queued'
    check (status in ('queued','running','done','failed')),
  attempts int default 0,
  progress jsonb default '{}'::jsonb,     -- {stage, percent, message}
  locked_at timestamptz,
  created_at timestamptz default now()
);

-- Usage / quota tracking
create table usage_log (
  id bigserial primary key,
  user_id uuid not null,
  document_id uuid,
  model text,
  input_tokens int,
  output_tokens int,
  created_at timestamptz default now()
);
```

### Row Level Security (required)

```sql
alter table documents enable row level security;
alter table pages enable row level security;
alter table chunks enable row level security;
alter table sections enable row level security;
alter table items enable row level security;
alter table flashcards enable row level security;
alter table conversations enable row level security;
alter table messages enable row level security;

-- Owner-only access example (repeat pattern for child tables via document ownership)
create policy "own documents" on documents
  for all using (auth.uid() = user_id) with check (auth.uid() = user_id);

create policy "own pages" on pages
  for select using (exists (select 1 from documents d where d.id = pages.document_id and d.user_id = auth.uid()));
-- Repeat the same select policy for chunks, sections, items.
-- flashcards, conversations: user_id = auth.uid().
-- messages: via conversation ownership.
-- The worker uses the service-role key and bypasses RLS; never expose that key to the browser.
```

Storage: private bucket `pdfs`, path `user_id/document_id.pdf`, policy allows only the owner to read/write their folder.

## 11. Structured Output Schemas and Prompts

### 11.1 Section synthesis output (Pydantic / JSON Schema shape)

Every Gemini synthesis call must use structured output (`response_mime_type = application/json` with a response schema). Reject and retry once on schema failure.

```json
{
  "section_title": "string",
  "key_points": [
    {
      "text": "max 25 words",
      "high_yield": true,
      "citations": [{ "page_pdf": 12, "quote": "verbatim text from the page" }]
    }
  ],
  "tables": [
    {
      "title": "string",
      "tier": "source | derived",
      "columns": ["string"],
      "rows": [
        {
          "cells": ["string"],
          "citations": [{ "page_pdf": 14, "quote": "verbatim" }]
        }
      ]
    }
  ],
  "dosages": [
    {
      "drug": "string",
      "indication": "string",
      "dose": "string exactly as in source",
      "route": "string",
      "frequency": "string",
      "max_dose": "string or null",
      "nursing_considerations": "string or null",
      "high_yield": true,
      "citations": [{ "page_pdf": 22, "quote": "verbatim" }]
    }
  ],
  "lab_values": [
    {
      "test": "string",
      "normal_range": "string exactly as in source",
      "unit": "string",
      "significance": "string or null",
      "citations": [{ "page_pdf": 30, "quote": "verbatim" }]
    }
  ],
  "red_flags": [
    {
      "sign_or_symptom": "string",
      "why_it_matters": "string",
      "action": "string or null",
      "citations": [{ "page_pdf": 18, "quote": "verbatim" }]
    }
  ],
  "mnemonics": [
    {
      "mnemonic": "string",
      "expansion": ["string"],
      "tier": "source | derived",
      "citations": [{ "page_pdf": 9, "quote": "verbatim" }]
    }
  ],
  "intuition": [
    {
      "title": "string",
      "story": "max 60 words, no numbers, no doses, no thresholds",
      "relates_to_item_hint": "string"
    }
  ],
  "suggested_questions": ["string (max 12 words)"]
}
```

### 11.2 Synthesis system prompt (starting point; refine during Phase 4)

```text
You are a nursing exam-prep extraction engine. You are given the verbatim text of
specific pages from a nursing PDF. Each page is prefixed with [PAGE <pdf_index>].

RULES (strict):
1. Use ONLY the provided text. Never use outside medical knowledge.
2. Every item in key_points, tables, dosages, lab_values, red_flags, mnemonics MUST include
   at least one citation with page_pdf and a "quote" copied CHARACTER FOR CHARACTER from that page.
   The quote must be 5 to 40 words and contain the exact numbers/units you report.
3. Copy numbers, doses, units, and ranges EXACTLY as written. Never convert, round, or infer.
4. If a value is not explicitly in the text, omit the item. Do not guess.
5. Prefer tables and short bullets. No paragraph above 25 words.
6. "intuition" items are optional analogies to aid memory. They MUST NOT contain any digits,
   units, doses, drug names, thresholds, or clinical claims that are not obvious restatements
   of cited items. They are never cited and will be shown as "Do Not Quote in Exam".
7. Mark high_yield=true only for items the text itself emphasizes (bold, boxed, "important",
   "remember", "always", "never", repeated, or in a summary box).
8. Return JSON matching the provided schema. No extra text.
```

### 11.3 RAG answer system prompt

```text
You answer a nursing student's question using ONLY the numbered context passages below.
Each passage has a page number. If the passages do not contain the answer, return
{"not_found": true, "bullets": []}.

Return JSON: {"not_found": bool, "bullets": [{"text": str, "page_pdf": int, "quote": str}]}

Rules:
- Each bullet must be supported by a quote copied character for character from the cited passage.
- Max 6 bullets, each max 30 words. No introductions, no conclusions.
- Copy doses, values, and units exactly.
- Never add information that is not in the passages. Never use general knowledge.
```

### 11.4 Flashcard generation

Generate programmatically from **verified** items (no LLM needed for most):

- Dosage card: front = "Dose of {drug} for {indication}?", back = dose/route/frequency + page chip.
- Lab card: front = "Normal {test}?", back = range + unit + page chip.
- Red flag card: front = "Why is {sign} a red flag?", back = why_it_matters + page chip.
- Mnemonic card: front = mnemonic name, back = expansion.

## 12. Verification Layer (the trust engine)

Implement as a pure, well-tested Python module `verify.py`. It is the most important code in the project.

### 12.1 Normalization

```python
def normalize(s: str) -> str:
    # lowercase, unify unicode (NFKC), replace smart quotes/dashes,
    # remove hyphenation line breaks ("treat-\nment" -> "treatment"),
    # collapse whitespace, strip spaces around punctuation
```

### 12.2 Quote check

For each citation `{page_pdf, quote}`:

1. Load `pages.text` for that `pdf_index`; normalize both.
2. **Exact substring** match → score 1.0.
3. Else fuzzy partial match (`rapidfuzz.fuzz.partial_ratio`). Accept if score ≥ `QUOTE_MATCH_THRESHOLD` (default 92).
4. Else check neighbor pages (±1) in case of page-split text; if found, auto-correct `page_pdf` and record `corrected=true`.
5. Else mark citation `failed`.

### 12.3 Numeric fidelity check

For dosages, lab values, and tables:

1. Extract all numeric tokens (including decimals, ranges like `0.5–1`, fractions, percentages) from every output field (`dose`, `normal_range`, `max_dose`, table cells).
2. Each numeric token must appear in the **verified citation quote** (after normalization of dashes and decimal formatting).
3. Any token missing → `verification_status='failed'`, reason `numeric_not_in_quote`.

### 12.4 Item status

| Condition | Status |
|---|---|
| All citations pass and numeric check passes | `verified` |
| Some citations pass, others fail, numeric check passes | `partial` (show with "Check source" chip) |
| Numeric check fails or no citation passes | `failed` (hidden from dashboard) |
| Tier is `intuition` and passes intuition rules | `not_applicable` |

### 12.5 Intuition rules

Reject (drop, never show) an intuition item if it:

- contains any digit, or a unit token (mg, mcg, mL, mmol, mEq, %, etc.),
- mentions a drug name that appears in the section's items list only if... (simple rule: reject if it contains any drug name at all),
- exceeds 60 words.

### 12.6 Derived tier rule

A `derived` table is allowed only if every row has citations that pass 12.2 and 12.3. The UI shows "Derived from pages 12, 14, 15".

### 12.7 Q&A verification

Apply 12.2 and 12.3 to each answer bullet against the **retrieved chunks' pages**. Drop failed bullets. If all bullets drop, return `not_found`. Show "N statements removed because they could not be verified" when bullets were dropped.

### 12.8 Stats

Per document, store counts: `verified`, `partial`, `failed`, `total`, and show "Verified X of Y facts" on the dashboard header.

## 13. API Surface and Project Structure

### 13.1 Worker API (FastAPI)

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Liveness and wake-up ping |
| POST | `/jobs/poll` | (internal loop, not public) claim and run next job |
| POST | `/ask` | Body `{document_id, question, conversation_id?}`. Auth via Supabase JWT |
| POST | `/documents/{id}/reprocess` | Re-run synthesis only (debug) |
| GET | `/documents/{id}/stats` | Verification and token stats |

All endpoints require a valid Supabase JWT (verify signature and extract `sub`). The poller runs as a background task started at app startup, plus a lightweight `/health` that an external cron (e.g., GitHub Actions schedule or UptimeRobot) pings to reduce cold starts.

### 13.2 Next.js routes

| Route | Page |
|---|---|
| `/login` | Auth |
| `/` | Library: list of documents + upload card |
| `/d/[id]` | Topic Master Dashboard |
| `/d/[id]/ask` | RAG Q&A |
| `/d/[id]/study` | Flashcards / quiz |
| `/d/[id]/pdf?page=N` | In-app PDF viewer |
| `/settings` | Theme, notifications, delete data |

### 13.3 Monorepo layout

```text
nursedeck/
├─ README.md
├─ SPEC.md                      # this file
├─ .github/workflows/ci.yml
├─ supabase/
│  ├─ migrations/               # SQL from Section 10
│  └─ seed.sql
├─ web/                         # Next.js app (Vercel)
│  ├─ app/
│  │  ├─ (auth)/login/page.tsx
│  │  ├─ page.tsx
│  │  └─ d/[id]/{page.tsx,ask/page.tsx,study/page.tsx,pdf/page.tsx}
│  ├─ components/
│  │  ├─ dashboard/{SectionCard,ClinicalTable,DosageSheet,LabTable,RedFlagCallout,MnemonicCard,IntuitionCallout,PageChip,SourceDrawer,HighYieldToggle}.tsx
│  │  ├─ qa/{ChatPanel,AnswerBullets,NotFoundCard}.tsx
│  │  ├─ study/{FlashCard,QuizRunner}.tsx
│  │  └─ upload/{UploadCard,ProgressTracker}.tsx
│  ├─ lib/{supabase.ts,schemas.ts,api.ts,format.ts}
│  ├─ public/{manifest.webmanifest,icons/}
│  └─ tests/
├─ worker/                      # FastAPI (Render Free, Docker)
│  ├─ Dockerfile
│  ├─ requirements.txt
│  ├─ app/
│  │  ├─ main.py
│  │  ├─ config.py              # env vars, thresholds, model names
│  │  ├─ poller.py
│  │  ├─ ingest/{extract.py,ocr.py,pagemap.py,tables.py,chunk.py,embed.py,outline.py}
│  │  ├─ synth/{prompts.py,schemas.py,runner.py,flashcards.py}
│  │  ├─ verify/{normalize.py,quotes.py,numbers.py,intuition.py,status.py}
│  │  ├─ rag/{retrieve.py,rrf.py,answer.py}
│  │  ├─ llm/{gemini.py,ratelimit.py,usage.py}
│  │  └─ db.py
│  └─ tests/
└─ eval/
   ├─ golden/                   # annotated facts per sample PDF (YAML/JSON)
   ├─ run_eval.py
   └─ report.md
```

### 13.4 Environment variables

```text
# web/.env.local
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_WORKER_URL=

# worker/.env
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=         # server only, never in browser
SUPABASE_JWT_SECRET=
GEMINI_API_KEY=
GEMINI_MODEL_SYNTH=gemini-3.8-flash        # confirm free list in AI Studio
GEMINI_MODEL_FAST=gemini-3.5-flash-lite    # OCR fallback, RAG, simple explanations
GEMINI_EMBED_MODEL=gemini-embedding-2      # or gemini-embedding-001
GROQ_API_KEY=                              # fallback provider
GROQ_MODEL=openai/gpt-oss-20b              # or openai/gpt-oss-120b
EMBED_DIM=768                              # output_dimensionality for embeddings
GEMINI_RPM=                                # from AI Studio rate-limit page
GEMINI_TPM=
QUOTE_MATCH_THRESHOLD=92
MAX_PDF_MB=25                              # 1 GB Supabase storage = about 40 files
MAX_PAGES=250
DAILY_TOKEN_BUDGET_PER_USER=
RETRIEVAL_MIN_SCORE=
SYNTH_PAGES_PER_CALL=8
PORT=10000                                 # Render sets this; default is 10000
```

## 14. Development Phases (step by step)

> Execute in order. After each phase, run its acceptance checks, commit, and write a short note in `CHANGELOG.md`.
> Phases 0–9 build the core app. Phase 10 adds the low-cost extras from `SUGGESTIONS.md`.
> Steps and limits below were checked on 21 Dec 2026 against official docs and current SDKs (links in Section 16 and `SUGGESTIONS.md` §7). Free tiers change. At the start of each phase, re-read the links in `docs/free-tier-limits.md` and update env values, not code.

### 14.0 Fixed decisions for every phase

| Topic | Decision (checked 21 Dec 2026) |
|---|---|
| Web | Next.js 16 (App Router, Turbopack), TypeScript, Tailwind, shadcn/ui. Needs Node.js 20.9 or newer. Deploy on Vercel Hobby. |
| Worker | Python 3.12 + FastAPI in Docker on **Render Free**: 0.1 CPU, 512 MB RAM, 750 instance hours/month, sleeps after 15 minutes idle, wakes in about 1 minute. Hugging Face Spaces Docker is not free for a free account (needs PRO), so do not use it. |
| Worker port | Bind `0.0.0.0` and read `$PORT` (Render default is 10000). A wrong host or port makes the deploy fail with "no open ports detected". |
| LLM SDK | Use **`google-genai`**: `from google import genai`, `client = genai.Client()`. The old `google-generativeai` package (`import google.generativeai`) has no support since Nov 2025. |
| Text models | Env vars only. Starting values: `GEMINI_MODEL_SYNTH=gemini-3.8-flash`, `GEMINI_MODEL_FAST=gemini-3.5-flash-lite`. Confirm the free list in AI Studio in Phase 0. |
| Embeddings | `GEMINI_EMBED_MODEL=gemini-embedding-2` (or `gemini-embedding-001`), `output_dimensionality=768`, `EMBED_DIM=768`. Both models default to 3072 dims; the docs recommend 768, 1536 or 3072. Input limits: embedding-001 takes 2048 tokens, embedding-2 takes 8192 tokens. |
| Fallback LLM | Groq via the `groq` Python SDK. `GROQ_MODEL=openai/gpt-oss-20b` (fast) or `openai/gpt-oss-120b` (better). Free plan, read on the day from the console Limits page: about 10–30 RPM, 100–1,000 RPD, 8K TPM, 200K TPD. Do not use `llama-3.3-70b-versatile` or `llama-3.1-8b-instant` (enterprise-only since Aug 2026). |
| OCR | Tesseract first (`tesseract-ocr` apt package + `pytesseract` wrapper). Gemini vision only when Tesseract text is poor. |
| Gemini limits and data use | Exact free RPM/RPD are shown only in AI Studio, per project. Daily limit resets at midnight Pacific time (about 12:30–13:30 IST). Free-tier content may be used to improve Google products. Groq does not train on inputs. Tell the user before the first upload. |
| Database | Supabase Free: 2 projects, 500 MB database, **1 GB file storage**, project pauses after 7 days idle. Enable `vector` with schema `extensions`; HNSW index works for 768-dim vectors. |
| PWA | Next.js 16 builds with Turbopack. Use **`@serwist/turbopack`**. Do not use `next-pwa` (unmaintained) or `@serwist/next` (works only with `next build --webpack`). |
| Secrets | Gemini, Groq and the Supabase service-role key stay in the Render worker env. The browser gets only `NEXT_PUBLIC_*` values. |

---

### Phase 0 — Skeleton, keys and free-tier baseline

**Goal:** an empty but deployable web app, worker and database, with every key and model checked by a smoke test.

**Steps**

1. Install Node.js 20.9+, Python 3.12, Git, Docker (for local tests), and use the CLI as `npx supabase@latest`.
2. Create the monorepo folders from Section 13.3 (`web/`, `worker/`, `supabase/migrations/`, `.github/workflows/`, `docs/`).
3. Create the web app (Turbopack is the default build):
   ```bash
   npx create-next-app@latest web --ts --tailwind --eslint --app --no-src-dir --import-alias "@/*" --use-npm
   cd web
   npx shadcn@latest init
   npx shadcn@latest add button card tabs sheet badge dialog progress
   ```
   Make dark the default theme (`.dark` on `<html>`).
4. Create the worker skeleton:
   ```bash
   python -m venv worker/.venv && source worker/.venv/bin/activate
   pip install fastapi "uvicorn[standard]" pymupdf pdfplumber pytesseract pillow rapidfuzz supabase google-genai groq pydantic httpx python-multipart
   pip freeze > worker/requirements.txt
   ```
   `worker/app/main.py` has `GET /health` returning `{"status": "ok"}`. CORS allows only the web origin.
5. Add `worker/Dockerfile`:
   ```dockerfile
   FROM python:3.12-slim
   ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
   RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr \
       && rm -rf /var/lib/apt/lists/*
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY app ./app
   CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
   ```
   Test locally: `docker build -t nursedeck-worker worker`, then `docker run --rm -p 10000:10000 -e PORT=10000 nursedeck-worker`, then open `http://localhost:10000/health`.
6. Create one free Supabase project. Add a first migration with extensions and the private bucket:
   ```sql
   create extension if not exists vector with schema extensions;
   create extension if not exists pg_trgm with schema extensions;
   insert into storage.buckets (id, name, public) values ('pdfs', 'pdfs', false)
     on conflict (id) do nothing;
   ```
   Link and push with the CLI (v3 syntax):
   ```bash
   npx supabase login
   npx supabase link --project-ref <project-ref>
   npx supabase db push --dry-run --remote
   npx supabase db push --remote
   ```
   `--linked` and `--project-ref` on `db push` are deprecated in CLI v3; use `--remote`.
7. Create keys:
   - Gemini: make a key in Google AI Studio. Open the Rate limits page for the project and write down today's free models and limits.
   - Groq: make a key at console.groq.com/keys. Write down today's Free plan limits from console.groq.com/settings/limits.
   - Put keys only in local `worker/.env` (gitignored) and in Render env vars.
8. Write a smoke script `worker/app/llm/smoke.py` that calls each service and fails loudly:
   - Gemini text with JSON output:
     ```python
     from google import genai
     client = genai.Client()  # reads GEMINI_API_KEY
     resp = client.models.generate_content(
         model=os.environ["GEMINI_MODEL_FAST"],
         contents='Return JSON: {"ok": true, "echo": "hi"}',
         config={"response_mime_type": "application/json",
                 "response_json_schema": {"type": "object",
                     "properties": {"ok": {"type": "boolean"}, "echo": {"type": "string"}},
                     "required": ["ok", "echo"]}},
     )
     ```
     Pydantic classes also work: pass the class to `response_schema` and read `resp.parsed`. If `response_schema` rejects a schema, use `response_json_schema=MyModel.model_json_schema()`.
   - Embeddings:
     ```python
     from google.genai import types
     emb = client.models.embed_content(
         model=os.environ["GEMINI_EMBED_MODEL"], contents=["test"],
         config=types.EmbedContentConfig(output_dimensionality=768,
                                         task_type="RETRIEVAL_DOCUMENT"),
     )
     assert len(emb.embeddings[0].values) == 768
     ```
   - Groq:
     ```python
     from groq import Groq
     out = Groq().chat.completions.create(
         model=os.environ["GROQ_MODEL"],
         messages=[{"role": "user", "content": "Reply with the word ok"}],
     )
     ```
   Run it locally and once in the Render Shell.
9. Deploy:
   - Web: import the repo in Vercel (Hobby plan), root directory `web`, add `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_WORKER_URL`.
   - Worker: Render → New → Web Service → Docker. Root Directory `worker`; Dockerfile Path `./Dockerfile` (or `worker/Dockerfile` if root is the repo root); Instance Type **Free**; Health Check Path `/health`; add all worker env vars.
   - Confirm the cold start: the first request after 15 idle minutes takes about 1 minute.
10. CI: `.github/workflows/ci.yml` runs web lint, typecheck and build, and worker `ruff` + `pytest`. Keep `keepalive.yml` for Phase 9.
11. Write `docs/free-tier-limits.md`: date checked, today's numbers, source links from `SUGGESTIONS.md` §7.

**Acceptance**

- `curl -s https://<worker>.onrender.com/health` returns 200 (wait for the wake-up on the first call).
- The smoke script passes locally and in the Render Shell; it prints the embedding length and the reply from Groq.
- `docs/free-tier-limits.md` has today's limits and links.
- The Vercel URL shows the skeleton with no console errors.

---

### Phase 1 — Parsing spike (de-risk first)

**Goal:** prove text, OCR and table extraction on real nursing PDFs before building any UI.

**Steps**

1. Collect 3–5 sample PDFs: one table-heavy, one scanned, one two-column, one mixed. Keep them in `eval/samples/` (gitignored if copyrighted).
2. `extract.py`: PyMuPDF page text in block order. Record `chars_per_page` and image count. Flag a page as scanned when it has fewer than 100 characters and at least one image.
3. `ocr.py`, in this order:
   1. Rasterize one page at a time with PyMuPDF at 200–300 DPI, then free the image (the worker has 512 MB RAM and 0.1 CPU).
   2. Run Tesseract: `pytesseract.image_to_string(img, lang="eng")`. For table-like pages also try `config="--psm 6"`.
   3. Measure quality: word count and mean confidence from `pytesseract.image_to_data`.
   4. If quality is poor (for example mean confidence below 60), send the page image to Gemini vision with `GEMINI_MODEL_FAST`.
   5. Store `text_source` as `native`, `ocr_tesseract` or `ocr_gemini` (extend the `pages` check constraint to match).
   6. Cache OCR results by (file hash, page) so a retry never pays twice.
   Continuous: Tesseract is free and has no quota, so try it first. On 0.1 CPU a scanned page can take tens of seconds; measure it and write the number down.
4. `pagemap.py`: read printed page labels from header/footer or bookmarks. If absent, store null.
5. `tables.py`: pdfplumber table rows. If a table is not confident, keep the text. Route table-heavy pages to Gemini vision if the text path fails.
6. Add the CLI `python -m app.ingest.spike path.pdf`. It prints per-page stats and writes `report.json`.
7. Inspect 20 pages per sample by hand, especially drug tables. Write `docs/parsing-findings.md`.
8. **Decision gate:** if native text is poor on table pages, make vision the default for pages flagged table-heavy. If Tesseract is too slow on Free CPU, document the seconds/page and use Tesseract only on pages with little text, or switch to Gemini vision first and watch the quota.

**Acceptance**

- 95% or more of pages extract to readable text on the samples.
- Dosage tables are either structured or routed to the vision path.
- `docs/parsing-findings.md` has seconds per page, OCR source chosen per sample page, and Gemini call counts.

---

### Phase 2 — Database, auth, upload

**Goal:** a signed-in user can upload a PDF, see it in the library, and delete it.

**Steps**

1. Write migrations from Section 10 plus extensions, bucket and RLS policies. Set `chunks.embedding` to `vector(768)` to match `EMBED_DIM`. Keep the HNSW index. Push with `npx supabase db push --remote` after `--dry-run`.
2. Add email magic-link auth (Google optional) in `web/`. Protect `/` and `/d/*`.
3. Build the Library page and `UploadCard`:
   - Check type `application/pdf`, size ≤ `MAX_PDF_MB` (default 25 so 1 GB storage holds about 40 files), and the `%PDF-` magic bytes.
   - Compute SHA-256 in the browser (`crypto.subtle`).
   - Get a signed upload URL and upload to `pdfs/{user_id}/{document_id}.pdf`.
4. Insert a `documents` row (`queued`) and a `jobs` row (`ingest`). If the hash already exists for this user, open the old document and spend nothing.
5. Add Settings → storage used, and **Delete document** now (remove the storage object and all rows). This is the main control for the 1 GB storage limit.
6. Add RLS tests: user A cannot read or delete user B's rows or files. The service-role key is worker-only.

**Acceptance**

- Upload works on a phone and on a laptop; duplicate upload reuses the old document.
- Delete removes the storage object and all rows.
- RLS tests pass.

---

### Phase 3 — Ingestion worker on Render

**Goal:** the worker turns an uploaded PDF into pages, chunks, embeddings and an outline, and stays awake for the whole job.

**Steps**

1. **Poller:** claim jobs with `SELECT ... FOR UPDATE SKIP LOCKED`; mark `running`; write `progress`; retry up to 3 times with backoff; mark `failed` with a clear error. Run it as a FastAPI background task in the same process. Render background workers and cron jobs are not free, so do not split them out.
2. **Stay awake during a job:** Render spins down a Free service after 15 minutes without inbound traffic, and background work does not count as traffic. Therefore the web app polls `GET /documents/{id}/progress` every 20 seconds while a job is active. This request keeps the instance awake.
3. **Stages, idempotent and resumable, in order:** download the PDF from Storage (service role) → extract/OCR pages (skip pages that already exist) → page map → tables → chunk → embeddings → outline. Store the file hash; same hash means reuse, no new calls.
4. **Chunking:** split at headings when found, else about 800–1000 tokens with 100-token overlap. Never split a table row. Store `page_start` and `page_end`. Chunks of 1000 tokens fit both embedding models (limits 2048 and 8192 tokens).
5. **Embeddings:** batch about 16–32 chunks per call:
   ```python
   emb = client.models.embed_content(
       model=os.environ["GEMINI_EMBED_MODEL"], contents=batch,
       config=types.EmbedContentConfig(output_dimensionality=int(EMBED_DIM),
                                       task_type="RETRIEVAL_DOCUMENT"),
   )
   ```
   Write `emb.embeddings[i].values` to `chunks.embedding`. Retry 429 with the delay from the error. When a daily limit is reached, stop cleanly and let the next run resume.
6. **Outline:** PDF bookmarks/TOC first, else headings by font size or weight, else fixed windows of about 10 pages with LLM-made titles. Target 8–20 sections for a 150-page PDF.
7. **Rate limiting and usage:** `llm/ratelimit.py` (token bucket from env `GEMINI_RPM`, `GEMINI_TPM`), `llm/usage.py` logs tokens to `usage_log`, and a per-user daily budget guard. Because Google does not publish free-tier RPM/RPD, the limiter numbers come from `docs/free-tier-limits.md` (read in AI Studio). Start conservative and tune after the first real run.
8. **Progress UI:** plain-language stage names. Polling every 20 seconds is the default. Use Supabase Realtime only if it is reliable on the free project.
9. **Memory discipline:** one page at a time, never hold all page images, close the PDF, avoid loading the whole file into several copies.
10. **Cold start:** the web pings `/health` on app open and shows "Waking the server (up to ~1 minute)" and retries.

**Acceptance**

- A 150-page text PDF runs end to end on Render Free in one study session. Write time, chunk count and token count to `docs/ingest-notes.md`.
- Stop the Render service mid-job, then open the app again: the job resumes without duplicate pages or chunks.
- A scanned sample PDF ingests; each page records its OCR source.
- The web polls every 20 seconds and the instance does not sleep mid-job.

---

### Phase 4 — Synthesis + verification

**Goal:** produce verified dashboard items for every section.

**Steps**

1. Write `verify/` with unit tests first (cases in Section 15).
2. `synth/runner.py`: for each section, build the prompt from that section's pages (batch `SYNTH_PAGES_PER_CALL`, default 8) and call Gemini with structured output:
   ```python
   resp = client.models.generate_content(
       model=os.environ["GEMINI_MODEL_SYNTH"],
       contents=prompt,
       config={
           "response_mime_type": "application/json",
           "response_schema": SectionSynthesis,   # Pydantic model from Section 11
           "system_instruction": SYNTH_SYSTEM_PROMPT,
       },
   )
   data = resp.parsed
   ```
   Validate with Pydantic again. Retry once on schema or parse errors. If a schema is rejected, send `response_json_schema=SectionSynthesis.model_json_schema()` instead. Keep the prompt rules from Section 11.2.
3. Run verification on every item. Store `verification_status` and detail. Failed items are hidden from the dashboard.
4. Merge duplicates across page batches (same drug + indication, same test name).
5. Mark `high_yield` by the prompt rule and emphasis markers on cited pages.
6. Update `sections.status`, then set `documents.status='ready'` and write `stats` (verified, partial, failed, tokens).
7. Never re-synthesize the same hash. Log token usage.
8. **Quota behavior:** on a 429 or daily-limit error, finish the current section, keep the sections done, set the job back to `queued` with "Daily free limit reached. Will continue automatically." and retry after the reset, or when the user taps Continue. The Gemini daily reset is midnight Pacific time (about 12:30–13:30 IST).
9. **Estimate before spending:** show "This PDF will use about X% of today's free quota". Estimate = sections × batches + embedding batches + Gemini-vision pages. If it is too high, process the first N sections tonight and the rest after the reset.
10. Run on all samples and write verified/partial/failed rates to `eval/report.md`.

**Acceptance**

- Verification unit tests pass.
- 95% or more of displayed citations are valid on the samples.
- Zero intuition items with digits, units or drug names.
- Failed items never appear on the dashboard.
- An exhausted key or forced 429 pauses the job cleanly and resumes later without repeating finished sections.

---

### Phase 5 — Topic Master Dashboard UI

**Goal:** a fast, scannable dashboard for a tired user.

**Steps**

1. Build `/d/[id]` with header (title, page count, "Verified X of Y facts", High-yield toggle, disclaimer strip).
2. Section navigation: sticky chips on mobile, sidebar on desktop.
3. Components:
   - `ClinicalTable` (horizontal scroll with a sticky first column on mobile)
   - `DosageSheet` (drug, dose, route, frequency, max dose, nursing note)
   - `LabTable`
   - `RedFlagCallout` (red, icon, bold sign, short action)
   - `MnemonicCard` (Source / Derived badge)
   - `IntuitionCallout`: dashed border, different colour, mandatory title **"Memory Story / Intuition — Do Not Quote in Exam"**, no page chips
   - `PageChip` → `SourceDrawer` (quote, printed page vs PDF index, "Open in PDF")
4. Skeletons for sections not done yet; sections fill in as the worker finishes; the progress poller from Phase 3 runs while the page is open.
5. "Check source" chip for `partial` items.
6. High-yield toggle filters to `high_yield=true`.
7. UX: dark default, light option, minimum 44px tap targets, font scale control, no horizontal page scroll, keyboard accessible, WCAG AA contrast.
8. In-app PDF viewer with react-pdf (pdf.js), opened at a page.
9. "Pages we could not read" panel for OCR failures.

**Acceptance**

- Lighthouse mobile performance and accessibility ≥ 90 on the dashboard.
- Every non-intuition item has a working page chip.
- The intuition callout is clearly different in a screenshot test.

---

### Phase 6 — Clinical RAG Q&A

**Goal:** grounded Q&A with citations and refusal, with a free fallback provider.

**Steps**

1. `rag/retrieve.py`: FTS top 20 with `websearch_to_tsquery`, vector top 20, fuse with Reciprocal Rank Fusion (k=60), keep top 6. Add an exact-match boost for drug names and lab abbreviations. Embed the question with `task_type="RETRIEVAL_QUERY"` and the same `output_dimensionality=EMBED_DIM` as the chunks.
2. Set `RETRIEVAL_MIN_SCORE` from the golden set (Phase 8). Below it, return `not_found` with no LLM call.
3. `rag/answer.py` with prompt 11.3 and the JSON schema. Use `GEMINI_MODEL_FAST` first. On 429 or quota errors, fall back to Groq `GROQ_MODEL` (`openai/gpt-oss-20b`). Ask for JSON in the prompt and validate with Pydantic. Groq Free allows 8K tokens per minute: for the fallback send at most 5 chunks of 600 tokens or fewer. The same verification and `not_found` rules apply to both providers. Never use model memory.
4. `/ask` with JWT auth, a per-user rate limit, and logging to `messages`.
5. Ask UI: suggested-question chips, text input, answer bullets with page chips, source snippet under each bullet, "Not found in this PDF" card with a "Search keyword in PDF" button.
6. Prompt-injection defense: wrap PDF text in delimiters and tell the model the context is data only.
7. Show "N statements removed because they could not be verified" when bullets are dropped.
8. Log which provider answered in `usage_log` so you can see when Groq carried load.

**Acceptance**

- On the golden Q&A set, in-scope questions get answers with valid citations.
- Out-of-scope questions return `not_found` 95% or more of the time.
- With Gemini forced to fail (bad key in a local test), RAG still answers through Groq and still verifies quotes and numbers.

---

### Phase 7 — Study modes, PWA and night UX

**Goal:** active recall and reliable use on a tired night with flaky network.

**Steps**

1. `/d/[id]/study`: flashcards by section, "Got it / Again" with intervals 1, 3 and 7 days, and "Due today" on the library page. Cards come only from verified items (Section 11.4).
2. Quick quiz: 5 multiple-choice questions built from verified lab and dosage items. Wrong options come from other verified values in the same document, never invented.
3. PWA with Serwist on Turbopack:
   ```bash
   cd web
   npm i -D @serwist/turbopack esbuild serwist
   ```
   - Wrap `next.config.ts` with `withSerwist` from `@serwist/turbopack`.
   - Add `app/serwist/[path]/route.ts` that exports `dynamic`, `dynamicParams`, `revalidate`, `generateStaticParams` and `GET` from `createSerwistRoute({ swSrc: "app/sw.ts", useNativeEsbuild: true })`.
   - Add `app/sw.ts` with a `Serwist` instance: `NetworkFirst` for `/d/*` HTML and dashboard data reads, `StaleWhileRevalidate` for static assets. Register only in production.
   - Add `app/manifest.ts` (name, icons, `display: "standalone"`, dark colours).
   Do not use `next-pwa` (unmaintained) or `@serwist/next` (webpack only).
4. Offline banner. A dashboard opened once stays readable offline. Buttons that need the network are disabled offline.
5. "Quick revise" high-yield mode, one card at a time. Completion toast.
6. Settings: theme, font scale, storage used, delete document, delete account.

**Acceptance**

- The app installs as a PWA on Android and iPhone.
- A dashboard opened once loads from cache in airplane mode.
- The service worker is not active in development.
- Cards come only from verified items.

---

### Phase 8 — Evaluation harness

**Goal:** measure quality and cost with clear go/no-go thresholds.

**Steps**

1. Create `eval/golden/<doc>.yaml` with about 50 hand-marked facts per sample PDF: `{type, expected_value, page_pdf, quote}` for dosages, lab values and red flags, plus 10 Q&A pairs (5 out of scope).
2. `eval/run_eval.py` writes `eval/report.md` with:
   - citation validity (quote exists on the cited page)
   - numeric fidelity (displayed doses and values equal the source)
   - coverage (share of golden facts found)
   - refusal correctness (out-of-scope → `not_found`)
   - intuition safety (zero digits or drug names)
   - tokens and wall-clock time per document, and provider mix (Gemini vs Groq)
3. Thresholds (change only with a written reason):
   - citation validity ≥ 95%
   - numeric fidelity ≥ 98%
   - intuition safety = 100%
   - refusal correctness ≥ 95%
   - coverage ≥ 70% (informational for MVP)
4. If dosage fidelity is low, show the verbatim source quote for dosage and lab items instead of a rewritten cell.
5. Add a short eval smoke test to CI with a small sample. Use only fake or public-domain text in the repo.

**Acceptance:** the report is generated and meets the thresholds, or has a written mitigation.

---

### Phase 9 — Hardening, keep-alive, pilot

**Goal:** ready for 3–10 pilot users, and the free stack stays free and awake in study hours.

**Steps**

1. **Security:** RLS tests, service key only on the worker, JWT checks, magic-byte check, page and size limits, rate limits, CORS limited to the web origin, short-lived signed URLs.
2. **Observability:** structured logs in the worker, an error boundary in the web app, a simple admin page (service-role only) with jobs, failures and tokens per user.
3. **Quota UX:** a clear "Daily free limit reached. Continue tomorrow." card that shows what is done, with a Continue button.
4. **Cold-start handling:** ping `/health` on app open and show the wake-up message.
5. **Onboarding (3 screens):** Source vs Derived vs Intuition; the study-aid disclaimer; free-tier privacy ("Uploaded pages may be reviewed by Google to improve its products. Upload only material you may share."). Accept once and store it. State that Groq does not train on inputs.
6. **Feedback:** a "Wrong / unclear" button on every item writes to a `feedback` table.
7. **Keep-alive cron** (`.github/workflows/keepalive.yml`). Rules checked 21 Dec 2026:
   - GitHub schedules run at most every 5 minutes, in UTC by default (an optional per-entry `timezone:` exists since March 2026; UTC is safer).
   - They run only from the default branch. Runs can be late or dropped at busy times, and the top of the hour is busy, so avoid minute `0`.
   - On a public repo, schedules turn off after 60 days with no repo activity.
   - Ping every 10 minutes only in her study hours. Example (UTC) for 06:00–08:00 and 21:00–01:00 IST:
     ```yaml
     on:
       schedule:
         - cron: "2-59/10 0-2,15-19 * * *"
       workflow_dispatch:
     jobs:
       ping:
         runs-on: ubuntu-latest
         steps:
           - run: curl -fsS --max-time 90 "${{ secrets.WORKER_URL }}/health"
     ```
   - Study hours only, because Render gives 750 instance hours a month: 24/7 pinging would use about 744 hours and leave no room, while about 7 hours a day uses about 217 hours.
   - Add a free uptime monitor as a backup ping (check its current free plan), because GitHub runs can be late or dropped. The ping also touches Supabase through the worker, which helps against the 7-day pause.
8. **Runbook and README:** how to swap `GEMINI_API_KEY` or `GROQ_API_KEY`, change models, re-check limits, delete data, recover from sleep or quota errors. Show storage used in Settings and delete finished modules.
9. **Pilot:** onboard 3–10 users. Track time saved per module, "did you double-check?" survey, week-2 return rate, and flags per 100 items.

**Acceptance**

- A full Playwright e2e on a mobile viewport passes: sign-up → upload → dashboard → ask → study.
- The keep-alive run has no gap longer than 15 minutes in study hours for 3 days.
- Render monthly usage stays under 400 instance hours.
- The worker wakes from sleep when the app opens.
- `README.md`, `docs/runbook.md` and `docs/free-tier-limits.md` are current.

---

### Phase 10 — Cost-free extras (from `SUGGESTIONS.md`)

**Goal:** add the extra study features in the order that adds little or no cost and cannot weaken fact checking. Each step is a small release with its own check.

**Steps**

1. **Exam countdown and nightly plan** (no LLM): exam date per subject, a simple plan from sections and due cards, "Tonight" card on the home screen.
2. **Five-minute revision mode** (no LLM): verified high-yield items, one at a time, swipe to move.
3. **Listen mode** (no LLM): browser `SpeechSynthesis` reads key points aloud. Works offline on most phones.
4. **Mind maps** (no LLM): render verified key points as a map with Markmap (free, open source) or Mermaid. Each node opens its source quote. Never add a node from text that failed verification.
5. **"Explain simply" box** (cheap LLM): `GEMINI_MODEL_FAST`. Show it in a separate dashed box titled "Simple explanation — not for exam quoting". Apply the intuition rules (Section 12.5): no digits, units, doses or drug names not present in the section's source items. Cache one result per item.
6. **Weak-topic tracker** (no LLM): count "Again" cards and quiz mistakes, show "Revise these tonight".
7. **Anki export** (no LLM): download a TSV with front, back and page reference. Anki imports text files for free.
8. **Previous-year question mapping** (reuse retrieval, small LLM use): upload an old question paper, split by question number, find the closest chunks with the existing retrieval, count repeated chapters, show "frequently asked". Run once per paper and cache the result.
9. **Only after all above:** Telegram bot (free Bot API; nightly reminder and card of the day via a scheduled workflow), explanations in her first language (simple box only; quotes stay in the PDF language), and search across all PDFs. Each is a new short phase with its own acceptance check.

**Acceptance for each step**

- No new unverified fact can appear; "Explain simply" items pass the intuition rules in tests.
- No LLM call where plain code works.
- Works on a phone, and with a cached dashboard offline where it makes sense.
- Tests exist for new mapping and export logic. Record token use before and after.

---

## 15. Testing and Evaluation Plan

| Level | What | Tooling |
|---|---|---|
| Unit | Verification functions, chunking, RRF, page map, intuition rules | pytest |
| Integration | Ingest a small sample PDF end to end against a test Supabase project | pytest + docker |
| Component | Dashboard components render states (loading, partial, failed hidden) | Vitest + Testing Library |
| E2E | Signup → upload → dashboard → ask → study on mobile viewport | Playwright |
| Security | RLS isolation, storage isolation, JWT checks | pytest + scripts |
| Quality | Golden set metrics and thresholds (Phase 8) | `eval/run_eval.py` |
| Accessibility | Lighthouse and axe in CI | Lighthouse CI |

**Critical test cases for the verification layer:**

- Dose altered: output "500 mg", quote says "50 mg" → `failed`.
- Quote paraphrased rather than verbatim → fuzzy score below threshold → `failed`.
- Correct quote but wrong page, found on ±1 page → corrected and flagged.
- Intuition story contains "4 hours" → dropped.
- Q&A bullet with a number not in the quote → dropped.

## 16. Free-Tier Constraints and Mitigations

> **Important:** Free-tier limits change frequently. The building agent must verify current limits from official docs during Phase 0 and record them in `docs/free-tier-limits.md`. Do not hardcode assumptions.

| Service | Check | Mitigation |
|---|---|---|
| **Gemini API** | Exact free RPM/RPD are shown only in AI Studio per project (not published). Free models change; check the pricing page. Free-tier content may be used to improve Google products. Daily reset at midnight Pacific (about 12:30–13:30 IST) | Rate limiter and daily budget guard; process section by section; cache by file hash; resume after quota resets; tell pilot users plainly about data-use terms. If privacy is unacceptable for licensed content, document the paid-tier alternative |
| **Groq (fallback)** | Free plan about 10–30 RPM, 100–1,000 RPD, 8K TPM, 200K TPD; read today's numbers on the console Limits page. Does not train on inputs | Use only for RAG answers and short prompts when Gemini is out of quota; send at most 5 chunks of ≤ 600 tokens per RAG call |
| **Vercel Hobby** | Function timeout, non-commercial restriction | No heavy work on Vercel; all processing on the worker; the pilot is non-commercial |
| **Supabase Free** | 2 projects, 500 MB database, **1 GB storage**, pauses after 7 days idle, Realtime limits | Enforce `MAX_PDF_MB=25`; show storage used; delete finished modules; keep-alive ping in study hours; poll as a fallback when Realtime is limited |
| **Render Free** (Hugging Face Spaces Docker is not free for a free account) | 0.1 CPU, 512 MB RAM, 750 instance hours/month, sleeps after 15 min without inbound traffic, about 1 min wake-up, no persistent disk | Bind `0.0.0.0` and `$PORT`; web polls job progress every 20 s while a job runs; keep-alive cron only in study hours (about 217 h/month); keep memory low (one page at a time, no full-document images in RAM); persist nothing locally |
| **Overall** | Total tokens per PDF × PDFs per user × users | Add a cost model script `scripts/estimate_tokens.py`; show an upload warning if a PDF would exceed the user's remaining daily budget |

Treat "100% free tier" as a **pilot constraint**, not a product promise.

## 17. Security, Privacy, Legal

- **Private by default:** Each user's PDFs and derived data are visible only to them (RLS + storage policies). No sharing, no cross-user search.
- **No training use:** Do not use uploaded content for model training or analytics beyond operational metrics.
- **Copyright:** Users upload licensed books. Show terms: "Upload only material you have the right to use. Files are stored privately and can be deleted any time."
- **Data deletion:** One-click delete of a document removes storage object, pages, chunks, items, flashcards, and messages.
- **Secrets:** Service-role and Gemini keys exist only on the worker. Rotate if leaked.
- **Disclaimers:** Persistent: *"Study aid only. Verify against your textbook and institutional protocols. Not for clinical decisions. Normal ranges and protocols vary by region and institution."*
- **Input hardening:** Validate PDF magic bytes, limit pages, sandbox parsing (catch exceptions per page), treat PDF text as untrusted data (prompt-injection defense).
- **Student data:** Collect only email and usage metrics. Provide account deletion.

## 18. Risks and Open Questions

| Risk | Impact | Mitigation |
|---|---|---|
| Table/dosage extraction errors | Wrong facts shown | Verification layer; vision path for table pages; fall back to verbatim quotes |
| Gemini free quota exhausted | Slow or paused processing | Section-level resume, budget guard, user messaging |
| Printed page vs PDF index mismatch | Confusing citations | Show both; link into in-app viewer by PDF index |
| Mnemonics/stories embed wrong facts | Misleading memory | Three tiers, intuition rules, strict callout label |
| Free hosts sleep | Slow first request | Health ping, wake-up UX |
| Free-tier data terms conflict with licensed content | Legal/privacy concern | Disclose; offer paid-tier option; keep to pilot |
| Differentiation vs NotebookLM-like tools | Weak positioning | Emphasize nursing schema, verification, fact/intuition separation |
| Passive reading reduces retention | Poor outcomes | Flashcards, quiz, quick revise |

**Open questions to resolve during build (record answers in `docs/decisions.md`):**

1. Which Gemini model and embedding model/dimension are available on the free tier today?
2. Does native extraction suffice for the sample tables, or is the vision path required by default?
3. What `RETRIEVAL_MIN_SCORE` best separates in-scope from out-of-scope questions on the golden set?
4. Is Realtime sufficient on the free tier, or should polling be the default?

## 19. Definition of Done

The MVP is done when **all** are true:

- [ ] A new user can sign up, upload a 150-page PDF, and see a populated dashboard without writing any prompt.
- [ ] Every item shown as Source or Derived has a verified page citation and a viewable verbatim quote.
- [ ] Failed-verification items are not shown as facts.
- [ ] The Intuition callout is visually distinct, labeled "Memory Story / Intuition — Do Not Quote in Exam", and contains no numbers, units, or drug names.
- [ ] Q&A answers only from the PDF and returns "Not found in this PDF" when appropriate.
- [ ] Flashcards and quick revise work from verified items only.
- [ ] PWA installs; last dashboards load offline.
- [ ] RLS isolation tests pass.
- [ ] Evaluation report meets the Phase 8 thresholds (or documents mitigations).
- [ ] Everything runs on free tiers with documented limits.
- [ ] README, runbook, and decisions docs are complete.

## 20. Instructions to the Building Agent

1. **Read this entire file before writing code.** Then restate the plan briefly and begin Phase 0.
2. **Work phase by phase.** Do not start a phase until the previous phase's acceptance criteria pass. Commit at the end of each phase with a clear message.
3. **De-risk first.** Phase 1 (parsing spike) is deliberately early. If extraction quality is poor, stop and report findings rather than building on top of it.
4. **Never weaken Section 5 or Section 12.** If a shortcut would let an unverified clinical fact appear as a fact, do not take it. Ask me instead.
5. **Do not invent clinical content.** Test fixtures must use clearly fake or public-domain text, and never real copyrighted textbook pages committed to the repo.
6. **Configurable, not hardcoded:** Model names, thresholds, limits, and budgets come from environment variables or `config.py`.
7. **Verify free-tier limits from official docs** instead of relying on memory, and record sources.
8. **Write tests alongside code**, especially for `verify/`. Keep functions small and pure where possible.
9. **Keep the UI minimal and calm.** Fewer elements, larger text, strong hierarchy, dark mode default.
10. **Report blockers early** with options and a recommendation rather than silently changing scope.
11. **At the end of each phase,** output: what was built, how to run it, test results, known issues, and the next phase.

---

*End of specification.*
