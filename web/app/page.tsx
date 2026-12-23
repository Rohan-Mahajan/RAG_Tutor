"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { FileText, MessageSquare, BookOpen } from "lucide-react";

interface DocumentSummary {
  id: string;
  title: string;
  status: string;
  page_count: number | null;
  created_at: string;
}

export default function Home() {
  const router = useRouter();
  const [user, setUser] = useState<{ id: string; email?: string } | null>(null);
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadSessionAndDocs() {
      const {
        data: { session },
      } = await supabase.auth.getSession();
      const currentUser = session?.user
        ? { id: session.user.id, email: session.user.email }
        : null;
      setUser(currentUser);

      if (currentUser) {
        const { data } = await supabase
          .from("documents")
          .select("id, title, status, page_count, created_at")
          .order("created_at", { ascending: false });
        setDocuments(data ?? []);
      }
      setLoading(false);
    }

    loadSessionAndDocs();

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(async (_event, session) => {
      const currentUser = session?.user
        ? { id: session.user.id, email: session.user.email }
        : null;
      setUser(currentUser);
      if (currentUser) {
        const { data } = await supabase
          .from("documents")
          .select("id, title, status, page_count, created_at")
          .order("created_at", { ascending: false });
        setDocuments(data ?? []);
      } else {
        setDocuments([]);
      }
      setLoading(false);
    });

    return () => subscription.unsubscribe();
  }, []);

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <p className="text-sm text-muted-foreground">Loading...</p>
      </div>
    );
  }

  if (!user) {
    return (
      <div className="min-h-screen bg-background">
        <div className="mx-auto flex max-w-2xl flex-1 flex-col items-center gap-6 px-4 py-16">
          <header className="flex flex-col items-center gap-4 text-center">
            <h1 className="text-3xl font-bold tracking-tight">NurseDeck</h1>
            <p className="text-lg text-muted-foreground">
              AI-powered study aid for nursing students
            </p>
            <Badge variant="secondary" className="w-fit">
              Phase 7: PWA + Study Modes
            </Badge>
          </header>

          <div className="grid gap-4 w-full">
            <Card className="cursor-pointer hover:bg-muted/50 transition-colors" onClick={() => router.push("/login")}>
              <CardHeader>
                <CardTitle className="text-base">Sign In</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                Sign in with email or Google to access your documents
              </CardContent>
            </Card>

            <Card className="opacity-50 cursor-not-allowed">
              <CardHeader>
                <CardTitle className="text-base">Upload PDF</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                Upload a nursing PDF (up to 25 MB) to get started
              </CardContent>
            </Card>
          </div>

          <div className="grid gap-4 w-full max-w-md">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Features</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-muted-foreground">
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4" />
                  <span>AI-structured revision sheets</span>
                </div>
                <div className="flex items-center gap-2">
                  <MessageSquare className="h-4 w-4" />
                  <span>Ask questions from your PDF</span>
                </div>
                <div className="flex items-center gap-2">
                  <BookOpen className="h-4 w-4" />
                  <span>Flashcards and quizzes</span>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="border-b">
        <div className="mx-auto max-w-6xl px-4 py-3">
          <div className="flex items-center justify-between">
            <h1 className="text-lg font-semibold">NurseDeck</h1>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" onClick={() => router.push("/settings")}>
                Settings
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={async () => {
                  await supabase.auth.signOut();
                  setUser(null);
                }}
              >
                Sign Out
              </Button>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        <div className="mb-6 flex items-center justify-between">
          <h2 className="text-xl font-semibold">My Documents</h2>
          <Button onClick={() => router.push("/upload")}>
            <FileText className="mr-2 h-4 w-4" />
            Upload PDF
          </Button>
        </div>

        {documents.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-20">
            <div className="rounded-full bg-muted p-6">
              <FileText className="h-12 w-12 text-muted-foreground" />
            </div>
            <h2 className="mt-4 text-xl font-semibold">No documents yet</h2>
            <p className="mt-2 text-muted-foreground">
              Upload a PDF to get started with your nursing exam prep
            </p>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {documents.map((doc) => (
              <Card
                key={doc.id}
                className="cursor-pointer hover:bg-muted/50 transition-colors"
                onClick={() => router.push(`/d/${doc.id}`)}
              >
                <CardHeader className="flex flex-row items-start justify-between gap-2">
                  <CardTitle className="text-base line-clamp-2">{doc.title}</CardTitle>
                  <Badge variant={doc.status === "ready" ? "default" : "secondary"}>
                    {doc.status}
                  </Badge>
                </CardHeader>
                <CardContent className="text-xs text-muted-foreground">
                  {doc.page_count ? `${doc.page_count} pages` : "Processing..."}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}