# Free-Tier Limits (fill in after you create the accounts)

Last checked: TODO (date)
Checked by: TODO (your name)

Free tiers change. Read the official pages below on the day you set up the
accounts, write the numbers here, and update this file before each phase.

## 1. Google Gemini API (primary model provider)

Read the limits on the **Rate limits** page of your project in Google AI Studio.
Google does not publish free text-model RPM/RPD; only your project page shows them.

| Item | Value on setup day | Notes |
|---|---|---|
| Free text models available | TODO | e.g. which of Gemini 4 Hydrogen / 3.8 Flash / 3.5 Flash-Lite appear as "Free of charge" |
| `GEMINI_MODEL_SYNTH` chosen | TODO | starting value in `.env.example`: `gemini-3.8-flash` |
| `GEMINI_MODEL_FAST` chosen | TODO | starting value: `gemini-3.5-flash-lite` |
| `GEMINI_EMBED_MODEL` chosen | TODO | starting value: `gemini-embedding-2` (`EMBED_DIM=768`) |
| Requests per minute (RPM) | TODO | from AI Studio |
| Tokens per minute (TPM) | TODO | from AI Studio |
| Requests per day (RPD) | TODO | from AI Studio |
| Daily reset time | midnight Pacific time | about 12:30–13:30 IST |
| Free-tier data use | content may be used to improve Google products | tell the user before upload; show on the onboarding screen |

Sources: https://ai.google.dev/gemini-api/docs/pricing ,
https://aistudio.google.com/docs/rate-limits , https://ai.google.dev/gemini-api/terms

Smoke test result on setup day: TODO (pass/fail, date, model names)

## 2. Groq (fallback model provider)

Read exact numbers at https://console.groq.com/settings/limits (Free plan tab).

| Item | Value on setup day | Notes |
|---|---|---|
| `GROQ_MODEL` chosen | TODO | `openai/gpt-oss-20b` (fast) or `openai/gpt-oss-120b` (better) |
| Requests per minute | TODO | about 10–30 in Dec 2026 |
| Requests per day | TODO | about 100–1,000 in Dec 2026 |
| Tokens per minute | TODO | about 8,000 in Dec 2026 |
| Tokens per day | TODO | about 200,000 in Dec 2026 |
| Trains on inputs | No | |
| Old Llama models | not usable on Free since Aug 2026 | do not use `llama-3.3-70b-versatile` or `llama-3.1-8b-instant` |

Smoke test result on setup day: TODO (pass/fail, date, model name)

## 3. Supabase Free

| Item | Limit | Notes |
|---|---|---|
| Active projects | 2 | one for this app |
| Database size | 500 MB | |
| File storage | 1 GB | `MAX_PDF_MB=25` gives about 40 files |
| Project pause | after 7 days without activity | keep-alive ping in study hours helps |
| Project ref | TODO | from the dashboard URL |
| Bucket | `pdfs` (private) | created by the first migration |

Source: https://supabase.com/pricing

## 4. Vercel Hobby (web)

| Item | Limit | Notes |
|---|---|---|
| Personal, non-commercial use | yes | pilot only |
| Fast data transfer | 100 GB / month | |
| Function invocations | 1M / month | |

Source: https://vercel.com/pricing

## 5. Render Free (worker)

| Item | Limit | Notes |
|---|---|---|
| CPU / RAM | 0.1 CPU / 512 MB | process one page at a time |
| Instance hours | 750 / month per workspace | keep-alive only in study hours (about 217 h/month) |
| Idle sleep | after 15 min without inbound traffic | wakes in about 1 minute |
| Background workers / cron jobs | not free | run the poller inside the web service |
| Persistent disk | none | local files are lost on restart |
| Worker URL | TODO | e.g. `https://nursedeck-worker.onrender.com` |
| Dockerfile path on Render | TODO | `./Dockerfile` with root `worker` (or `worker/Dockerfile` with repo root) |

Source: https://render.com/docs/free

## 6. GitHub Actions (CI and keep-alive)

| Item | Limit | Notes |
|---|---|---|
| Minimum schedule interval | 5 minutes | |
| Time zone | UTC by default | optional per-entry `timezone:` since March 2026 |
| Delay / dropped runs | possible at busy times | avoid minute `0` |
| Public repo schedules | off after 60 days without repo activity | re-enable in Actions tab |

Source: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule

## 7. Deploy record

| Service | URL / ref | Date | Notes |
|---|---|---|---|
| Vercel web | TODO | TODO | |
| Render worker | TODO | TODO | `/health` returns 200 after wake-up |
| Supabase project | TODO | TODO | migrations pushed, bucket `pdfs` exists |
