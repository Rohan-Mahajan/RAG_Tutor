# NurseDeck Runbook

## Quick Links

- [Quick Start](#quick-start)
- [Environment Variables](#environment-variables)
- [Free Tier Limits](#free-tier-limits)
- [Troubleshooting](#troubleshooting)

## Quick Start

### Deploying to Production

1. **Web App (Vercel)**
   - Import GitHub repo
   - Set `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `NEXT_PUBLIC_WORKER_URL`
   - Deploy

2. **Worker (Render Free)**
   - Create New → Web Service → Docker
   - Root Directory: `worker`
   - Set all worker environment variables
   - Health Check Path: `/health`

3. **Database**
   - Push migrations: `npx supabase db push --remote`

## Environment Variables

### Worker (worker/.env)

```bash
# Supabase
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=

# Gemini
GEMINI_API_KEY=
GEMINI_MODEL_SYNTH=gemini-3.8-flash
GEMINI_MODEL_FAST=gemini-3.5-flash-lite
GEMINI_EMBED_MODEL=gemini-embedding-2

# Groq (fallback)
GROQ_API_KEY=
GROQ_MODEL=openai/gpt-oss-20b

# Limits
GEMINI_RPM=60
GEMINI_TPM=30000
DAILY_TOKEN_BUDGET_PER_USER=50000
EMBED_DIM=768

# Worker
MAX_PDF_MB=25
MAX_PAGES=250
SYNTH_PAGES_PER_CALL=8
QUOTE_MATCH_THRESHOLD=92
WEB_ORIGINS=http://localhost:3000
PORT=10000
```

### Web (web/.env.local)

```bash
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=
NEXT_PUBLIC_WORKER_URL=
```

## Free Tier Limits

Check current limits before deployment:

- **Gemini API**: Check [AI Studio](https://aistudio.google.com/) for your project
- **Groq**: Check [console.groq.com](https://console.groq.com/settings/limits)
- **Render Free**: 750 instance hours/month
- **Supabase Free**: 1 GB storage, 500 MB database

See `docs/free-tier-limits.md` for current numbers.

## Troubleshooting

### Worker is sleeping

**Problem**: First request takes 1 minute

**Solution**: 
- Enable keep-alive cron
- Or ping `/health` periodically

### Rate limited

**Problem**: Gemini returns 429

**Solution**:
- Wait for quota reset (midnight Pacific time)
- Increase `GEMINI_RPM` and `GEMINI_TPM` in environment
- Reduce `SYNTH_PAGES_PER_CALL`

### Storage quota exceeded

**Problem**: Can't upload new PDFs

**Solution**:
- Delete finished modules in Settings
- Check storage used in Settings

### Database connection failed

**Problem**: Worker can't connect to Supabase

**Solution**:
- Verify `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY`
- Check network connectivity
- Ensure extensions are enabled: `vector`, `pg_trgm`

### PDF processing fails

**Problem**: PDF extraction fails

**Solution**:
- Check PDF is not corrupted
- Verify Tesseract is installed (or set `GEMINI_API_KEY`)
- Check logs in Render dashboard

## Swapping API Keys

### Gemini API Key

1. Get new key from [AI Studio](https://aistudio.google.com/)
2. Update `GEMINI_API_KEY` in worker environment
3. Redeploy worker

### Groq API Key

1. Get new key from [console.groq.com](https://console.groq.com/keys)
2. Update `GROQ_API_KEY` in worker environment
3. Redeploy worker

## Recovery Procedures

### Cold Start Recovery

1. Worker sleeps after 15 min idle
2. First request wakes it (takes ~1 min)
3. UI shows "Waking up the server..." message
4. Retry automatically after 30 seconds

### Quota Exhaustion

1. Check current usage in worker logs
2. Wait for reset (midnight Pacific)
3. Or upgrade to paid tier

### Data Recovery

1. Supabase automatically backs up
2. Restore from backup if needed
3. Or re-upload PDF (same hash = reuse processed data)

## Keep-Alive Configuration

The `keepalive.yml` cron pings the worker every 10 minutes during study hours to prevent cold starts. Adjust the cron schedule based on your user base's study patterns.

Example for IST users (06:00-08:00 and 21:00-01:00):
```yaml
- cron: "2-59/10 0-2,15-19 * * *"  # UTC
```