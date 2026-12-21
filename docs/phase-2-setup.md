# Phase 2 Setup — Database, auth and upload

The Phase 2 code is in the repo. These steps need your Supabase project, so
they run on your accounts. Do them in order.

Last updated: 21 Dec 2026

## 1. Create the Supabase project

1. Make one project on the Free plan at https://supabase.com/dashboard.
2. Copy the project ref from the dashboard URL:
   `https://supabase.com/dashboard/project/<project-ref>`.
3. In **Project Settings → API**, copy:
   - Project URL (`SUPABASE_URL`)
   - `anon` public key (`SUPABASE_ANON_KEY`)
   - `service_role` secret key (`SUPABASE_SERVICE_ROLE_KEY`) — server only, never in the browser

## 2. Push the migrations

From the `worker/` folder:

```bash
npx supabase@latest login
npx supabase@latest link --project-ref <project-ref>
npx supabase@latest db push --dry-run --remote
npx supabase@latest db push --remote
```

The first migration creates the `vector` and `pg_trgm` extensions and the
private `pdfs` bucket. The second creates all tables from spec Section 10 and
the row level security policies.

If `db push` shows a problem, paste the error and we fix the SQL.

## 3. Allow the sign-in link to come back to the app

In **Authentication → URL Configuration**:

- Site URL: `http://localhost:3000` for local work (later change it to your Vercel URL).
- Redirect URLs: add both
  - `http://localhost:3000/auth/callback`
  - `https://<your-vercel-app>.vercel.app/auth/callback`

Email magic links work on the built-in email service. It has a small hourly
limit for the free project, which is fine for one or two users.

Note: the first sign-in link you click may show `http://localhost:3000` even on
Vercel if the Site URL is not updated. Keep the Site URL equal to where you use
the app.

## 4. Fill the local env files

- `web/.env.local` (copy `web/.env.local.example`):
  - `NEXT_PUBLIC_SUPABASE_URL`
  - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
  - `NEXT_PUBLIC_WORKER_URL` (leave empty until the worker is deployed)
  - `NEXT_PUBLIC_MAX_PDF_MB=25`
- `worker/.env` (copy `worker/.env.example`):
  - `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
  - `SUPABASE_ANON_KEY` — needed only for the RLS tests

## 5. Run the app locally

```bash
cd web
npm install
npm run dev
```

Open http://localhost:3000. It redirects to `/login`. Enter your email, open
the link from your inbox, and you land on the Library page.

Try these checks:
- Upload a PDF under 25 MB: it must appear in the Library.
- Upload the same PDF again: it must open the old document and spend nothing.
- Try a non-PDF file (rename a `.txt` to `.pdf`): it must be rejected.
- Open Settings: it shows storage used. Delete the document: the file and rows go away.

## 6. Run the RLS tests

The tests check that user B cannot read or delete user A's rows or files. They
create two temporary users and remove them at the end.

```bash
cd worker
.venv/bin/pytest -q tests/test_rls.py
```

Without the Supabase env vars the tests are skipped.

## Phase 2 acceptance checklist

- [ ] Migrations pushed (`documents`, `pages`, `chunks`, `sections`, `items`,
      `flashcards`, `conversations`, `messages`, `jobs`, `usage_log` exist).
- [ ] Magic link sign-in works and `/` redirects to `/login` when signed out.
- [ ] Upload works on a phone and on a laptop.
- [ ] Duplicate upload opens the old document.
- [ ] Delete removes the storage object and all rows.
- [ ] RLS tests pass (all 7).
