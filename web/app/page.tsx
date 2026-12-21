import { Suspense } from "react";
import { redirect } from "next/navigation";

import { AppHeader } from "@/components/layout/AppHeader";
import { DocumentList } from "@/components/library/DocumentList";
import { UploadCard } from "@/components/upload/UploadCard";
import { createClient } from "@/lib/supabase/server";
import type { DocumentRow } from "@/lib/types";

async function Library() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  const { data, error } = await supabase
    .from("documents")
    .select("id,title,storage_path,status,page_count,error,created_at")
    .order("created_at", { ascending: false });
  const documents = (data ?? []) as DocumentRow[];

  return (
    <>
      <AppHeader email={user.email} />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8">
        <div className="flex flex-col gap-1">
          <h1 className="text-2xl font-semibold tracking-tight">Library</h1>
          <p className="text-sm text-muted-foreground">
            Upload a topic PDF. Each PDF is stored once for your account.
          </p>
        </div>

        <UploadCard userId={user.id} />

        {error ? (
          <p className="text-sm text-destructive">
            Could not load your library: {error.message}
          </p>
        ) : (
          <DocumentList documents={documents} />
        )}

        <p className="text-xs text-muted-foreground">
          Study aid only. Verify against your textbook and institutional
          protocols. Not for clinical decisions.
        </p>
      </main>
    </>
  );
}

export default function Home() {
  return (
    <Suspense
      fallback={
        <p className="px-4 py-10 text-sm text-muted-foreground">Loading your library...</p>
      }
    >
      <Library />
    </Suspense>
  );
}
