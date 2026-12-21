import { Suspense } from "react";
import { redirect } from "next/navigation";

import { AppHeader } from "@/components/layout/AppHeader";
import { DocumentList } from "@/components/library/DocumentList";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { formatBytes } from "@/lib/format";
import { createClient } from "@/lib/supabase/server";
import type { DocumentRow } from "@/lib/types";

const STORAGE_LIMIT_BYTES = 1024 * 1024 * 1024; // Supabase Free: 1 GB

async function Settings() {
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

  const { data: objects } = await supabase.storage.from("pdfs").list(user.id, {
    limit: 1000,
  });
  const usedBytes = (objects ?? []).reduce((total, object) => {
    const size = Number((object.metadata as { size?: number } | null)?.size ?? 0);
    return total + (Number.isFinite(size) ? size : 0);
  }, 0);

  return (
    <>
      <AppHeader email={user.email} />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8">
        <div className="flex flex-col gap-1">
          <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
          <p className="text-sm text-muted-foreground">
            Account: {user.email}
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle>Storage</CardTitle>
            <CardDescription>
              {formatBytes(usedBytes)} used of {formatBytes(STORAGE_LIMIT_BYTES)} (free
              plan). Delete a document to free space. Its PDF and all its data are removed.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
              <div
                className="h-full bg-primary"
                style={{
                  width: `${Math.min(100, (usedBytes / STORAGE_LIMIT_BYTES) * 100).toFixed(1)}%`,
                }}
              />
            </div>
          </CardContent>
        </Card>

        <div className="flex flex-col gap-2">
          <h2 className="text-lg font-medium">Your documents</h2>
          {error ? (
            <p className="text-sm text-destructive">
              Could not load your documents: {error.message}
            </p>
          ) : (
            <DocumentList documents={documents} />
          )}
        </div>
      </main>
    </>
  );
}

export default function SettingsPage() {
  return (
    <Suspense
      fallback={
        <p className="px-4 py-10 text-sm text-muted-foreground">Loading settings...</p>
      }
    >
      <Settings />
    </Suspense>
  );
}
