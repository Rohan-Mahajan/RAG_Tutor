# NurseDeck — Feature Suggestions and Free-Resource Plan

This file adds to `NurseDeck_Build_Spec.md`. It does not replace it.
It covers two things:

1. Extra features that help a working nurse study at night in less time.
2. A plan to keep hosting, running and API cost at zero.

**Limits checked:** 21 Dec 2026. Free tiers change often. Check the links at the end before you depend on a number.

---

## 1. What the current spec already covers

- Upload of PDFs, including scanned pages (OCR).
- A Topic Dashboard made once at upload time: key points, tables, dosages, lab values, red flags, mnemonics.
- A check that every fact and number matches the PDF page. Failed items stay hidden.
- Intuition stories, kept apart from exam facts.
- RAG Q&A that answers only from the PDF, with page citations, and says "Not found in this PDF" when unsure.
- Flashcards, quick quiz, high-yield toggle, offline use, dark mode.
- Daily token budget and resume after quota limits.

Keep all of this. The suggestions below sit on top of it. None of them break the "verify every fact" rule.

---

## 2. Suggested extra features

### 2.1 High value for a tired night studier

| Feature | What it does | Why it helps | Free tools |
|---|---|---|---|
| **Exam countdown + nightly plan** | She enters the exam date and the PDFs for each subject. The app makes a simple day-by-day plan ("Tonight: 4 pages of dosage table + 10 cards"). | She opens the app and starts. No planning when tired. | Plain logic in the app. No API needed. |
| **Mind map per chapter** | Build a map from the verified key points: chapter → topic → sub-topic → fact. Tap a node to see the quote. | Good for a quick overview and for visual memory. | **Markmap** (free, open source) or **Mermaid** (free). Both make diagrams from text. No LLM call needed. |
| **"Explain simply" button** | One tap rewrites one verified fact in simple words. Shown in a separate box, like the intuition callout. The exam fact stays above it, unedited. | Fast understanding, but no risk to the exam wording. | Same Gemini key. Short prompt. |
| **"5-minute revision" mode** | One screen with only high-yield facts for a chapter. Swipe one card at a time. | Fits a short morning session. | Already in the spec as "Quick revise". Make it a top button on the home screen. |
| **Listen mode** | Reads the key points aloud while she cooks or travels. | Uses time that is not study time. | Browser **SpeechSynthesis** (free, built in, works offline on many phones). No API. |
| **Previous-year question mapping** | She uploads old question papers. The app finds the topic of each question in her PDF and shows which chapters repeat most. | Shows where marks come from. | RAG search that already exists. No extra model needed, or one small call per paper. |
| **Question-paper style quiz** | Short-answer and long-answer questions in exam format ("Write the nursing management of X"). Self-rate, then see the source page. | Trains for the real paper, not only recall. | Build from verified items. One LLM call per chapter, cached. |
| **Weak-topic tracker** | Cards rated "Again" and quiz mistakes collect in one list. The app shows "Revise these tonight". | Small, focused revision. | Simple counters in the database. No API. |
| **Anki export** | One button exports cards as an Anki deck. | Some students already use Anki and trust it. | **Anki** is free and open source. Export is a simple text file. |

### 2.2 Low cost, nice to have later

- **Telegram bot for reminders and quick doubts.** Free. It can send a nightly reminder, a "card of the day", or answer a typed doubt from the same PDFs. Good for a phone. Build it only after the web app works.
- **Explain in her first language.** Add a "Show explanation in Hindi / Marathi / …" option for the simple explanation only. Keep the exam fact and the quote in the PDF language. Same key, no extra cost.
- **Study streak.** Small, free, and gives a reason to open the app each night.
- **Search across all PDFs (later).** Multi-document Q&A is in the spec's "Not now" list. Add it after the single-PDF version is reliable.
- **Print-friendly one-page cheat sheet.** A clean printable summary per chapter. Useful for the morning before the exam.

### 2.3 Do not build now

These add cost, risk or work without much gain for one user:

- Native phone apps (the PWA installs on the home screen for free).
- Sign-in with many providers. Email magic link is enough.
- Payments, sharing between users, social features.
- Real-time voice chat. Listen mode is enough.
- Any feature that shows an unverified fact as an exam fact. This rule wins over every feature above.

---

## 3. Free stack: what is free today and its limits

### 3.1 AI models

| Provider | Free offer | Catch | Use for |
|---|---|---|---|
| **Google Gemini API** (primary) | Free tier on Gemini 4 Hydrogen, 3.8 Flash, 3.6 Flash, 3.5 Flash-Lite, 3.1 Flash-Lite, 3 Flash Preview, and the embedding models. | Exact RPM, TPM and RPD are **not published** now. Read them in AI Studio for your project. Daily limit resets at midnight Pacific time. **Free-tier content is used to improve Google products**, and reviewers may read prompts. | Synthesis, OCR of scanned pages, embeddings, RAG answers. |
| **Groq** (fallback) | About 10–30 requests/min, 100–1,000 requests/day, 8K tokens/min, 200K tokens/day. Open models `openai/gpt-oss-20b` and `openai/gpt-oss-120b`. | Daily token cap is small for big PDFs. **Does not train on your data.** Read today's numbers on the console Limits page. | Fallback for RAG answers and simple rewrites when Gemini has no quota. |
| **OpenRouter** (fallback) | Models with a `:free` suffix. About 20 requests/min, 50 requests/day (1,000/day after a one-time 10-credit purchase). | Free model list changes. Some model providers may train on inputs. | Second fallback only. |
| **Cloudflare Workers AI** | 10,000 Neurons per day. Does not train on your data. | "Neurons" are units of compute, not tokens. Hard to plan. | Optional. Not needed for the pilot. |

**Practical rule:** put the provider and model names in environment variables. Add one fallback provider (Groq). If Gemini returns 429, pause and resume later, or send only the small RAG call to Groq. Never send the same document twice: cache by file hash.

**Privacy note she must see:** on the Gemini free tier, her uploaded pages may be read by Google reviewers and used to improve Google products. Tell her this before the first upload. If the book is licensed or private, use Groq for the small calls where possible, or tell her the paid Gemini tier is the cleaner option. Add one line about this to the terms screen.

### 3.2 Hosting and storage

| Service | What is free | Catch | Role |
|---|---|---|---|
| **Vercel Hobby** | 100 GB transfer, 1M function calls/month. | Personal, non-commercial use. Functions are short-lived. | The Next.js web app. |
| **Supabase Free** | 2 active projects. 500 MB database, **1 GB file storage**, 5 GB egress, Realtime, Auth, pgvector. Projects pause after **7 days of inactivity**. | 1 GB storage fits about 20 PDFs of 50 MB. 500 MB database is tight if you store many big PDFs or many embeddings. | Auth, Postgres, vectors, file storage. |
| **Render Free** | 750 instance hours/month, 512 MB RAM, Docker. | Sleeps after **15 minutes** without traffic. Wake-up takes about **1 minute**. Suspended for the rest of the month if hours run out. | The FastAPI worker (PDF work). |
| **Cloudflare Workers** | 100,000 requests/day. | **10 ms CPU** per request on the free plan. Not enough for PDF parsing. | Optional: keep-alive cron, Telegram bot, static pages. |
| **GitHub Actions** | 2,000 minutes/month on private repos, free on public repos. | Not for user traffic. | CI, tests, and a scheduled keep-alive ping. |

**Example keep-alive ping.** One GitHub Actions cron runs every 10–12 minutes and calls the worker `/health`. This stops Render sleep in the hours she studies. It also helps stop Supabase pause. Run it only in her study hours (for example 06:00–08:00 and 21:00–01:00 local time) to stay well inside limits.

### 3.3 Free tools inside the app

- **PyMuPDF + pdfplumber** — PDF text and tables (already in the spec).
- **Tesseract** — offline OCR with no API cost. Use it first on scanned pages; use Gemini vision only when Tesseract output is poor. This saves quota.
- **rapidfuzz** — quote checks.
- **Markmap / Mermaid** — mind maps from text.
- **react-pdf (pdf.js)** — in-app PDF viewer.
- **SpeechSynthesis** — listen mode.
- **Anki** — free flashcard app for export.
- **Telegram Bot API** — free reminders and bot.
- **UptimeRobot** free plan — a second ping option if GitHub Actions is not enough.

---

## 4. Changes to make in the current spec

The spec is good. These points are out of date or worth adding:

1. **Hugging Face Spaces is no longer a free worker option.** A free account can now make only static HTML Spaces and up to 2 Gradio Spaces on ZeroGPU. Docker and Gradio Spaces on free CPU need PRO (about $9/month). **Use Render Free for the worker.** Keep the Dockerfile so you can move later.
2. **Add a fallback provider.** Add `LLM_PROVIDER`, `GROQ_API_KEY` and `GROQ_MODEL` to the worker environment. Use Groq for RAG answers and short prompts when Gemini is out of quota.
3. **Tighten the data plan for Supabase Free:**
   - 1 GB storage: set `MAX_PDF_MB=25` or lower, and show the used storage in Settings.
   - 500 MB database: store **chunk text once**. Do not keep a full copy of all page text in two tables. Keep embeddings at 768 dimensions (or lower if the model allows) and add an HNSW index.
   - Add a "Delete document" button from day one, and remove old uploads when a subject is done.
   - Add the keep-alive cron, and note the 7-day pause in the runbook.
4. **Tesseract before Gemini vision.** It is free and has no daily limit. Send a page to Gemini vision only when Tesseract fails or reads poorly.
5. **Free-tier model names.** Do not hardcode `gemini-2.5-flash`. Read `GEMINI_MODEL_SYNTH` and `GEMINI_MODEL_EMBED` from the environment. Check the current free list in AI Studio at setup and write it in `docs/free-tier-limits.md`.
6. **Check the free-tier limit numbers in AI Studio, not in blogs.** Google no longer prints the text-model RPM/RPD. The worker must treat 429 as "pause and resume", not as "fail".
7. **Add the plan, mind map, listen mode and 5-minute revision** to the MVP list only if time allows. The verified dashboard + RAG Q&A + flashcards come first.
8. **Quota budget per document.** Before synthesis, estimate calls: number of sections × pages per call + embeddings + OCR pages. Show "This PDF will use about X% of today's free quota". If it is too high, process the first N sections tonight and the rest tomorrow. The spec already supports resume.

---

## 5. How to keep the monthly bill at ₹0

1. **One key, held by you.** Keep the Gemini key only in the Render worker environment. She never sees or sets a key. You can swap the key in one place.
2. **Process each PDF once.** Cache by SHA-256 hash. Never re-run synthesis on the same file.
3. **Cheap model for cheap jobs.** Flash-Lite for short rewrites, simple explanations and RAG answers. The stronger Flash model only for section synthesis.
4. **Batch by section, not by page.** Fewer, larger calls use less overhead. Keep the page batch at 8–10 pages.
5. **Do not call an LLM for things code can do.** Flashcards, quizzes from existing items, mind maps, high-yield filters, the study plan and exports are all plain logic. This also keeps facts exact.
6. **Use the fallback only when needed.** Groq's 200K tokens/day is enough for a few RAG questions and small rewrites, not for a whole 200-page PDF.
7. **Nightly schedule.** Start big jobs at night, when she studies. Daily Gemini quota resets at midnight Pacific time (about 12:30–1:30 pm IST, depending on daylight saving). If quota runs out, the job pauses and resumes the next day. Tell her with a clear message.
8. **Watch the hosts, not only the model.** Keep-alive cron, delete old documents, keep the worker light (no full-page images held in memory) to stay inside 512 MB RAM.
9. **Alerts.** Send one weekly Telegram or email note to you with jobs failed, quota errors and storage used. Then you fix things before she is blocked.

**Simple cost expectation:** the pilot should cost $0. A single heavy PDF may take more than one day of Gemini free quota. That is a plan limit, not a failure. If Google changes the free tier, your fallback options are Groq (free, no training), a one-time $5–10 prepaid Gemini credit, or a small local model via Ollama on your own laptop (free, needs your hardware).

---

## 6. Order I suggest

The phases in `NurseDeck_Build_Spec.md` §14 now follow this order:

1. Spec Phases 0–9: worker on Render Free, Gemini via `google-genai`, Tesseract first, Groq fallback, PWA with Serwist, keep-alive in study hours.
2. Spec Phase 10: exam countdown + nightly plan, 5-minute revision, listen mode, mind map, simple-explanation box, weak-topic tracker, Anki export, previous-year question mapping.
3. Later, as new short phases: Telegram bot, local-language explanations, multi-PDF search.

---

## 7. Links to check limits (read these, not old blog posts)

- Gemini API pricing: https://ai.google.dev/gemini-api/docs/pricing
- Gemini API rate limits: https://aistudio.google.com/docs/rate-limits (exact limits: your AI Studio project page)
- Gemini API terms (data use): https://ai.google.dev/gemini-api/terms
- Groq rate limits: https://console.groq.com/docs/rate-limits
- OpenRouter free models: https://openrouter.ai/docs/api-reference/limits
- Cloudflare Workers limits: https://developers.cloudflare.com/workers/platform/limits/
- Cloudflare Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Supabase pricing: https://supabase.com/pricing
- Vercel pricing: https://vercel.com/pricing
- Render free tier: https://render.com/docs/free
- Hugging Face Spaces pricing: https://huggingface.co/pricing
