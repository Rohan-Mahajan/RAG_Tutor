import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { Suspense } from "react";

import { AppHeader } from "@/components/layout/AppHeader";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { createClient } from "@/lib/supabase/server";
import { STATUS_LABELS, type DocumentStatus } from "@/lib/types";

type DocumentInfo = {
  id: string;
  title: string;
  status: DocumentStatus;
  page_count: number | null;
  error: string | null;
};

async function DocumentContent({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  const { data } = await supabase
    .from("documents")
    .select("id,title,status,page_count,error")
    .eq("id", id)
    .maybeSingle();
  if (!data) notFound();

  const doc = data as DocumentInfo;

  return (
    <>
      <AppHeader email={user.email} />
      <main className="mx-auto flex w-full max-w-3xl flex-1 flex-col gap-6 px-4 py-8">
        <Link href="/" className="text-sm text-muted-foreground hover:underline">
          Back to library
        </Link>
        <Card>
          <CardHeader>
            <div className="flex flex-wrap items-center gap-2">
              <CardTitle className="text-xl">{doc.title}</CardTitle>
              <Badge variant={doc.status === "failed" ? "destructive" : "secondary"}>
                {STATUS_LABELS[doc.status] ?? doc.status}
              </Badge>
            </div>
            <CardDescription>
              {doc.page_count ? `${doc.page_count} pages` : "Page count after processing"}
              {doc.error ? ` - ${doc.error}` : ""}
            </CardDescription>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            The PDF is saved and the ingest job is queued. Reading, progress and
            the study dashboard arrive in Phase 3 and Phase 4.
          </CardContent>
        </Card>
      </main>
    </>
  );
}

export default function DocumentPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense
      fallback={
        <p className="px-4 py-10 text-sm text-muted-foreground">Loading document...</p>
      }
    >
      <DocumentContent params={params} />
    </Suspense>
  );
}
