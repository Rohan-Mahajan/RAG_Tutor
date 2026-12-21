-- Phase 2: full schema from Section 10 and row level security.
-- Push with:
--   npx supabase link --project-ref <project-ref>
--   npx supabase db push --dry-run --remote
--   npx supabase db push --remote
--
-- The worker uses the service-role key and bypasses RLS.
-- The web app uses the anon key with the signed-in user's session.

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
  text_source text not null default 'native'
    check (text_source in ('native','ocr_tesseract','ocr_gemini')),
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
  embedding extensions.vector(768),       -- must match EMBED_DIM
  tsv tsvector generated always as (to_tsvector('english', content)) stored
);
create index chunks_tsv_idx on chunks using gin (tsv);
create index chunks_vec_idx on chunks using hnsw (embedding extensions.vector_cosine_ops);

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

-- Usage / quota tracking (service role only; no user policies)
create table usage_log (
  id bigserial primary key,
  user_id uuid not null,
  document_id uuid,
  model text,
  input_tokens int,
  output_tokens int,
  created_at timestamptz default now()
);

-- ---------------------------------------------------------------------------
-- Row Level Security
-- ---------------------------------------------------------------------------
alter table documents enable row level security;
alter table pages enable row level security;
alter table chunks enable row level security;
alter table sections enable row level security;
alter table items enable row level security;
alter table flashcards enable row level security;
alter table conversations enable row level security;
alter table messages enable row level security;
alter table jobs enable row level security;
alter table usage_log enable row level security;

-- Documents: the owner can do everything with their own rows.
create policy "own documents" on documents
  for all to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- Child tables of documents: the owner can read only (the worker writes them).
create policy "own pages" on pages
  for select to authenticated
  using (exists (
    select 1 from documents d where d.id = pages.document_id and d.user_id = auth.uid()
  ));

create policy "own chunks" on chunks
  for select to authenticated
  using (exists (
    select 1 from documents d where d.id = chunks.document_id and d.user_id = auth.uid()
  ));

create policy "own sections" on sections
  for select to authenticated
  using (exists (
    select 1 from documents d where d.id = sections.document_id and d.user_id = auth.uid()
  ));

create policy "own items" on items
  for select to authenticated
  using (exists (
    select 1 from documents d where d.id = items.document_id and d.user_id = auth.uid()
  ));

-- Jobs: the owner can read, insert and delete jobs of their own documents.
-- Only the worker updates job status (service-role key).
create policy "own jobs read" on jobs
  for select to authenticated
  using (exists (
    select 1 from documents d where d.id = jobs.document_id and d.user_id = auth.uid()
  ));

create policy "own jobs insert" on jobs
  for insert to authenticated
  with check (exists (
    select 1 from documents d where d.id = jobs.document_id and d.user_id = auth.uid()
  ));

create policy "own jobs delete" on jobs
  for delete to authenticated
  using (exists (
    select 1 from documents d where d.id = jobs.document_id and d.user_id = auth.uid()
  ));

-- Flashcards and conversations: direct owner column.
create policy "own flashcards" on flashcards
  for all to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

create policy "own conversations" on conversations
  for all to authenticated
  using (auth.uid() = user_id)
  with check (auth.uid() = user_id);

-- Messages: through conversation ownership.
create policy "own messages" on messages
  for all to authenticated
  using (exists (
    select 1 from conversations c
    where c.id = messages.conversation_id and c.user_id = auth.uid()
  ))
  with check (exists (
    select 1 from conversations c
    where c.id = messages.conversation_id and c.user_id = auth.uid()
  ));
