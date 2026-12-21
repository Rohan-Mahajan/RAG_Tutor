-- Phase 0: required extensions and the private PDF bucket.
-- Push with:
--   npx supabase link --project-ref <project-ref>
--   npx supabase db push --dry-run --remote
--   npx supabase db push --remote

create extension if not exists vector with schema extensions;
create extension if not exists pg_trgm with schema extensions;

-- Private bucket. Files live at pdfs/<user_id>/<document_id>.pdf
insert into storage.buckets (id, name, public)
values ('pdfs', 'pdfs', false)
on conflict (id) do nothing;

-- Storage policies: a signed-in user can touch only their own folder
-- (the first path segment must equal their auth user id).
-- The worker uses the service-role key and bypasses these policies.
create policy "pdfs owner read"
  on storage.objects for select to authenticated
  using (bucket_id = 'pdfs' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "pdfs owner insert"
  on storage.objects for insert to authenticated
  with check (bucket_id = 'pdfs' and (storage.foldername(name))[1] = auth.uid()::text);

create policy "pdfs owner delete"
  on storage.objects for delete to authenticated
  using (bucket_id = 'pdfs' and (storage.foldername(name))[1] = auth.uid()::text);
