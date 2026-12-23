-- Allow authenticated users to queue jobs for their own documents
create policy "own jobs insert" on jobs
  for insert with check (
    exists (
      select 1 from documents d
      where d.id = jobs.document_id and d.user_id = auth.uid()
    )
  );
