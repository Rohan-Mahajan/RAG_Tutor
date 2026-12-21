"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { createClient } from "@/lib/supabase/client";

type Props = {
  documentId: string;
  title: string;
  storagePath: string;
};

/** Delete the stored PDF and the document row (child rows cascade). */
export function DeleteDocumentButton({ documentId, title, storagePath }: Props) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleDelete() {
    if (!window.confirm(`Delete "${title}"? This removes the PDF and all its data.`)) {
      return;
    }
    setError(null);
    setBusy(true);
    try {
      const supabase = createClient();
      const { error: storageError } = await supabase.storage
        .from("pdfs")
        .remove([storagePath]);
      if (storageError) throw storageError;

      const { error: rowError } = await supabase
        .from("documents")
        .delete()
        .eq("id", documentId);
      if (rowError) throw rowError;

      router.refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Delete failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col items-end gap-1">
      <Button variant="destructive" size="sm" disabled={busy} onClick={() => void handleDelete()}>
        {busy ? "Deleting..." : "Delete"}
      </Button>
      {error ? <p className="text-xs text-destructive">{error}</p> : null}
    </div>
  );
}
