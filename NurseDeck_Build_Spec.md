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
| Worker / backend | **Python 3.11 + FastAPI**, hosted on **Render (free web service)** or **Hugging Face Spaces (Docker)** | Heavy PDF work and long jobs need a real server, not serverless |
| PDF parsing | **PyMuPDF (`pymupdf`)** for text, blocks, page images; **pdfplumber** as a table-extraction helper | Strong text and layout extraction |
| OCR fallback | **Gemini vision on rasterized pages** (primary); **Tesseract** (optional offline fallback) | Handles scanned pages |
| LLM | **Google Gemini API (free tier)**, default model `GEMINI_MODEL_SYNTH` (a Flash-class model), configurable | Long context, structured JSON output |
| Embeddings | **Gemini embedding model** via `GEMINI_EMBED_MODEL`, configurable | Free tier, adequate for RAG |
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

    subgraph Worker["Worker API (FastAPI on Render / HF Spaces)"]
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
                         [Worker: FastAPI on Render/HF]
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
  text_source text not null default 'native' check (text_source in ('native','ocr')),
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
├─ worker/                      # FastAPI (Render / HF Spaces Docker)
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
GEMINI_MODEL_SYNTH=                # configurable Flash-class model
GEMINI_MODEL_OCR=
GEMINI_EMBED_MODEL=
EMBED_DIM=768
QUOTE_MATCH_THRESHOLD=92
MAX_PDF_MB=50
MAX_PAGES=250
DAILY_TOKEN_BUDGET_PER_USER=
RETRIEVAL_MIN_SCORE=
SYNTH_PAGES_PER_CALL=8
```

## 14. Development Phases (step by step)

> Execute in order. After each phase, run the acceptance checks, commit, and write a short note in `CHANGELOG.md`.

---

### Phase 0 — Foundation and Setup

**Goal:** Empty but deployable skeleton across all services.

Steps:

1. Create the monorepo structure from Section 13.3.
2. Create a Supabase project. Enable `vector` and `pg_trgm`. Create the private `pdfs` bucket.
3. Initialize `web/` with Next.js + TypeScript + Tailwind + shadcn/ui. Set dark theme as default.
4. Initialize `worker/` with FastAPI, a `/health` endpoint, and a Dockerfile.
5. Add `.env.example` files for both apps. Never commit secrets.
6. Add GitHub Actions: web lint+typecheck, worker `ruff` + `pytest`.
7. Deploy `web/` to Vercel and `worker/` to Render (Docker) or Hugging Face Spaces. Confirm `/health` is reachable.
8. Write `docs/free-tier-limits.md` by **checking each provider's current free-tier limits** (Gemini rate and token limits and data-use terms, Supabase storage and file size caps and inactivity pause, Vercel function timeouts, Render/HF sleep behavior). Do not assume numbers.

**Acceptance:** Web deploys; worker `/health` returns 200 from the web app; limits doc exists with source links.

---

### Phase 1 — Parsing Spike (de-risk first)

**Goal:** Prove text, table, and dosage extraction works on real PDFs before building anything else.

Steps:

1. Collect 3 to 5 sample nursing PDFs (include one with heavy tables, one scanned, one with two-column layout). Put them in `eval/samples/` (gitignored if copyrighted).
2. Write `worker/app/ingest/extract.py`: per-page text with PyMuPDF using block-order sorting; record `chars_per_page`.
3. Implement scanned-page detection (e.g., fewer than N characters or image-dominant page).
4. Implement `ocr.py`: rasterize at ~150–200 DPI, send to Gemini vision, return text. Cache by (file hash, page).
5. Implement `pagemap.py`: detect printed page labels (header/footer numbers, roman numerals); store `pdf_index` and `printed_label`. Fall back to `printed_label = null`.
6. Implement `tables.py`: use pdfplumber to detect tables; output as structured rows when confident; otherwise leave as text.
7. Create a CLI script `python -m app.ingest.spike path.pdf` that prints per-page stats and dumps a JSON report.
8. Manually inspect 20 pages per sample, especially drug tables. Write findings in `docs/parsing-findings.md`.
9. **Decision gate:** If native text extraction is poor for tables, add a "send page images to Gemini for table extraction" path for pages flagged as table-heavy.

**Acceptance:** On the samples, ≥95% of pages extracted with readable text; dosage tables are either correctly structured or routed to the vision path; findings documented.

---

### Phase 2 — Database, Auth, Upload

**Goal:** A signed-in user can upload a PDF and see it in their library.

Steps:

1. Apply all migrations from Section 10 including RLS and storage policies.
2. Implement Supabase Auth in `web/` (email magic link + Google). Protect routes.
3. Build the Library page with `UploadCard`: validate type and size (`MAX_PDF_MB`), compute SHA-256 client-side, upload via signed URL to `pdfs/{user_id}/{document_id}.pdf`.
4. On success, insert `documents` (status `queued`) and a `jobs` row (`type=ingest`).
5. If the hash already exists for the user, skip upload and open the existing document.
6. Show the document list with status badges.
7. Write RLS tests: user A cannot read user B's document, pages, items, or storage objects.

**Acceptance:** Upload works on mobile and desktop; duplicate upload reuses; RLS tests pass.

---

### Phase 3 — Ingestion Worker

**Goal:** Worker turns an uploaded PDF into pages, chunks, embeddings, and an outline.

Steps:

1. Implement `poller.py`: claim jobs with `FOR UPDATE SKIP LOCKED`, set `running`, update `progress` (`{stage, percent, message}`), retry up to 3 times with backoff, mark `failed` with an error message.
2. Implement ingestion stages in order: download PDF → extract/OCR pages → page map → tables → chunking → embeddings → outline.
3. **Chunking:** split along headings when detected, else ~800–1000 tokens with 100 token overlap; never split a table row; every chunk stores `page_start`/`page_end`.
4. **Embeddings:** batch calls through `llm/gemini.py` with rate limiting; store vectors; tsvector is auto-generated.
5. **Outline:** try PDF bookmarks/TOC first; else detect headings by font size/weight; else fall back to fixed windows of ~10 pages with LLM-generated titles. Create `sections` rows (target 8–20 sections for a 150-page PDF).
6. Implement `llm/ratelimit.py` (token bucket by RPM and TPM from env), `llm/usage.py` (log to `usage_log`), and a per-user daily budget guard.
7. Set `documents.status='outline_ready'` once sections exist.
8. Make every stage **idempotent and resumable** (skip pages/chunks that already exist).
9. Web: `ProgressTracker` subscribes to Realtime on `jobs`/`documents`; show stage names in plain language.

**Acceptance:** A 150-page PDF ingests end to end within free-tier limits; killing the worker mid-job and restarting resumes without duplicates; outline appears in the UI.

---

### Phase 4 — Synthesis + Verification

**Goal:** Produce verified dashboard items per section.

Steps:

1. Implement `verify/` modules exactly as Section 12, with unit tests first (TDD). Include test cases: exact quote, hyphenation break, smart quotes, wrong page by ±1, fabricated quote, altered dose (`50 mg` vs `500 mg`), intuition with digits.
2. Implement `synth/runner.py`: for each section, build the prompt from the section's pages (batch by `SYNTH_PAGES_PER_CALL`, merge results), call Gemini with the JSON schema, validate with Pydantic, retry once on schema failure.
3. Run verification on every item; write to `items` with status and detail.
4. Merge duplicates across page batches (same drug + same indication, same test name).
5. Mark `high_yield` per prompt rule 7; additionally boost items with citations on pages containing emphasis markers.
6. Generate flashcards from verified items (Section 11.4).
7. Update `sections.status` and emit progress after each section; the whole document completes by setting `documents.status='ready'` and writing `stats`.
8. Cache: never re-synthesize a document with an identical hash for the same user; store token usage.
9. Run synthesis on all samples; log verified/partial/failed rates to `eval/report.md`.

**Acceptance:** Verification unit tests pass; on samples, ≥95% of displayed (verified) citations are valid; zero intuition items with digits; failed items are hidden.

---

### Phase 5 — Topic Master Dashboard UI

**Goal:** Fast, scannable, tired-user-friendly dashboard.

Steps:

1. Build `/d/[id]` with header (title, pages, "Verified X of Y facts", High-yield toggle, disclaimer strip).
2. Section nav: sticky horizontal chips on mobile; sidebar on desktop.
3. Components:
   - `ClinicalTable` (horizontal scroll with sticky first column on mobile)
   - `DosageSheet` (card grid: drug, dose, route, frequency, max dose, nursing note)
   - `LabTable`
   - `RedFlagCallout` (red, icon, bold sign, short action)
   - `MnemonicCard` (tier badge: Source / Derived)
   - `IntuitionCallout`: visually distinct (dashed border, different background, icon), mandatory title **"Memory Story / Intuition — Do Not Quote in Exam"**, never has page chips
   - `PageChip` → opens `SourceDrawer` (quote, page label vs. PDF index, "Open in PDF")
4. Skeleton loading for sections still processing; sections fill in live via Realtime.
5. "Check source" warning chip for `partial` items.
6. High-yield toggle filters to `high_yield=true` items.
7. UX: dark default, light optional, min 44px tap targets, font scale control, no horizontal page scroll, keyboard accessible, WCAG AA contrast.
8. Build the in-app PDF viewer with react-pdf opening at a requested page.
9. Add a "Pages we couldn't read" panel for OCR failures.

**Acceptance:** Lighthouse mobile performance and accessibility ≥ 90 on the dashboard; every non-intuition item has a working page chip; intuition callout is visually unmistakable in screenshot tests.

---

### Phase 6 — Clinical RAG Q&A

**Goal:** Grounded Q&A with refusal.

Steps:

1. Implement `rag/retrieve.py`: FTS top 20 (`websearch_to_tsquery`), vector top 20, fuse with Reciprocal Rank Fusion (k=60), take top 6. Also exact-match boost for drug names and lab abbreviations.
2. Define `RETRIEVAL_MIN_SCORE` using the golden set (Phase 8); below it → `not_found` without calling the LLM.
3. Implement `rag/answer.py` with prompt 11.3, JSON schema, and verification 12.7.
4. Implement `/ask` with JWT auth, per-user rate limiting, and logging to `messages`.
5. Build the Ask UI: suggested-question chips (from `suggested_question` items), text input, answer as bullets with page chips, source snippet under each bullet, "Not found in this PDF" card with a "Search keyword in PDF" button.
6. Handle prompt-injection text inside PDFs: wrap context in delimiters and instruct the model to treat it as data.
7. Add a visible "N statements removed because they couldn't be verified" line when applicable.

**Acceptance:** On the golden Q&A set, in-scope questions are answered with valid citations; out-of-scope questions (e.g., unrelated topics, questions about content not in the PDF) return `not_found` ≥95% of the time.

---

### Phase 7 — Study Modes and Night UX

**Goal:** Active recall and reliable use on tired, flaky-network sessions.

Steps:

1. Build `/d/[id]/study`: flashcards by section, "Got it / Again" with simple intervals (1d, 3d, 7d), daily "Due today" count on the library page.
2. Quick quiz: 5-question multiple choice generated programmatically from verified lab and dosage items (distractors taken from other verified values in the same document, never invented).
3. PWA: manifest, icons, service worker caching app shell and last-opened dashboards (stale-while-revalidate). Offline banner.
4. Add completion notifications (in-app toast; optional Web Push only if free and simple).
5. "Quick revise" mode: High-yield items only, one card at a time, swipe navigation.
6. Settings: delete a document and all its derived data; delete account.

**Acceptance:** App installs as PWA; a previously opened dashboard loads offline; flashcards only use verified items.

---

### Phase 8 — Evaluation Harness

**Goal:** Make quality measurable, with go/no-go thresholds.

Steps:

1. Create `eval/golden/<doc>.yaml` with ~50 hand-annotated facts per sample PDF: `{type, expected_value, page_pdf, quote}` covering dosages, lab values, red flags, and 10 Q&A pairs (including 5 out-of-scope questions).
2. Implement `eval/run_eval.py` producing `eval/report.md` with:
   - **Citation validity** (quote exists on cited page)
   - **Numeric fidelity** (displayed doses and values equal the source)
   - **Coverage** (share of golden facts captured)
   - **Refusal correctness** (out-of-scope → not_found)
   - **Intuition safety** (zero digits or drugs)
   - Token usage and wall-clock time per document
3. Go/no-go thresholds (adjust only with a written reason):
   - Citation validity ≥ 95%
   - Numeric fidelity ≥ 98%
   - Intuition safety = 100%
   - Refusal correctness ≥ 95%
   - Coverage ≥ 70% (informational for MVP)
4. If dosage fidelity is below target, change the UI for dosage/lab sections to show the **verbatim source table or quote** instead of a model-rewritten cell.
5. Wire a small eval smoke test into CI (using a short sample).

**Acceptance:** Report generated; thresholds met or a documented mitigation is in place.

---

### Phase 9 — Hardening, Deployment, Pilot

**Goal:** Ready for 3–10 pilot users.

Steps:

1. Security review: RLS tests, service key only on worker, JWT verification, file type sniffing (magic bytes), size and page limits, rate limits, CORS restricted to the web origin.
2. Observability: structured logs in worker, error boundary in web, simple admin page (service-role gated) showing jobs, failures, token usage per user.
3. Quota UX: show a friendly "Daily free analysis limit reached, resume tomorrow" state.
4. Cold-start handling: web pings `/health` on app open; show wake-up message.
5. Add onboarding: a 3-screen intro explaining Source vs Derived vs Intuition, and the disclaimer. Require acceptance of terms once.
6. Add a feedback button on every item ("Wrong / unclear") writing to a `feedback` table with item ID.
7. Write `README.md` (setup, env vars, deploy) and `docs/runbook.md`.
8. Pilot plan: onboard 3–10 students; track time saved per module, "did you double-check?" survey, week-2 return rate, number of feedback flags per 100 items.

**Acceptance:** Full user journey (signup → upload → dashboard → ask → study) passes a Playwright e2e on mobile viewport; pilot checklist ready.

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
| **Gemini API** | Requests per minute, tokens per minute and per day, model availability, and whether free-tier inputs may be used to improve Google products | Rate limiter and daily budget guard; process section by section; cache by file hash; resume after quota resets; tell pilot users plainly about data-use terms. If privacy is unacceptable for licensed content, document the paid-tier alternative |
| **Vercel Hobby** | Function timeout, non-commercial restriction | No heavy work on Vercel; all processing on the worker; the pilot is non-commercial |
| **Supabase Free** | DB size, storage size, max upload size, project pause on inactivity, Realtime limits | Enforce `MAX_PDF_MB`; periodic keep-alive; clean up old data; poll as a fallback when Realtime is limited |
| **Render / HF Spaces Free** | Idle sleep, RAM/CPU limits, ephemeral disk | Keep memory low (stream pages, no full-document images in RAM); `/health` pinging; persist nothing locally; process pages in small batches |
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
