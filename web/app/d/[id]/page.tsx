"use client";

import { Suspense, use, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AlertCircle, FileText, MessageSquare, BookOpen } from "lucide-react";

// Types for our data models
interface Item {
  id: string;
  section_id: string;
  kind: "key_point" | "table" | "dosage" | "lab_value" | "red_flag" | "mnemonic" | "intuition" | "suggested_question";
  tier: "source" | "derived" | "intuition";
  high_yield: boolean;
  payload: any;
  citations: Array<{ page_pdf: number; quote: string }>;
  verification_status: "pending" | "verified" | "partial" | "failed" | "not_applicable";
}

interface SectionRow {
  id: string;
  title: string;
  ordinal: number;
  page_start: number;
  page_end: number;
  status: string;
}

interface Document {
  id: string;
  title: string;
  page_count: number | null;
  status: "uploaded" | "queued" | "processing" | "outline_ready" | "ready" | "failed";
  error?: string | null;
  stats?: {
    verified?: number;
    partial?: number;
    failed?: number;
    total?: number;
  };
}

export default function Dashboard({ params }: { params: Promise<{ id: string }> }) {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center">
          <div className="flex flex-col items-center gap-4">
            <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
            <p className="text-muted-foreground">Loading dashboard...</p>
          </div>
        </div>
      }
    >
      <DashboardContent params={params} />
    </Suspense>
  );
}

function DashboardContent({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [document, setDocument] = useState<Document | null>(null);
  const [sections, setSections] = useState<SectionRow[]>([]);
  const [items, setItems] = useState<Item[]>([]);
  const [progressMessage, setProgressMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [highYieldOnly, setHighYieldOnly] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const router = useRouter();
  const searchParams = useSearchParams();
  const section = searchParams?.get("section") || "all";

  useEffect(() => {
    let active = true;

    const fetchDocument = async () => {
      try {
        setError(null);

        const { data: doc, error: docErr } = await supabase
          .from("documents")
          .select("id, title, page_count, status, error, stats")
          .eq("id", id)
          .single();

        if (docErr) {
          throw new Error(docErr.message);
        }

        const [{ data: secRows }, { data: itemRows }] = await Promise.all([
          supabase
            .from("sections")
            .select("id, title, ordinal, page_start, page_end, status")
            .eq("document_id", id)
            .order("ordinal", { ascending: true }),
          supabase
            .from("items")
            .select("id, section_id, kind, tier, high_yield, payload, citations, verification_status")
            .eq("document_id", id)
            .order("ordinal", { ascending: true }),
        ]);

        if (!active) return;
        setDocument(doc as Document);
        setSections((secRows ?? []) as SectionRow[]);
        setItems((itemRows ?? []) as Item[]);
      } catch (err) {
        if (!active) return;
        console.error("Error fetching document:", err);
        setError(err instanceof Error ? err.message : "Failed to load document");
      } finally {
        if (active) setLoading(false);
      }
    };

    fetchDocument();

    const interval = setInterval(async () => {
      const workerUrl = process.env.NEXT_PUBLIC_WORKER_URL;
      if (workerUrl) {
        try {
          const res = await fetch(`${workerUrl}/documents/${id}/progress`);
          if (res.ok) {
            const p = await res.json();
            if (active && p?.progress?.message) {
              setProgressMessage(p.progress.message);
            }
          }
        } catch {
          // Worker may be waking up
        }
      }
      await fetchDocument();
    }, 20000);

    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [id]);

  const handleHighYieldToggle = (enabled: boolean) => {
    setHighYieldOnly(enabled);
  };

  const handleAskClick = () => {
    router.push(`/d/${id}/ask`);
  };

  const handleStudyClick = () => {
    router.push(`/d/${id}/study`);
  };

  const handleViewPdf = () => {
    router.push(`/d/${id}/pdf?page=1`);
  };

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
          <p className="text-muted-foreground">Loading dashboard...</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle className="text-lg">Error Loading Document</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-red-500">{error}</p>
            <Button className="mt-4" onClick={() => router.push("/")}>
              Back to Library
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!document) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Card className="w-full max-w-md">
          <CardHeader>
            <CardTitle className="text-lg">Document Not Found</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              The document you're looking for doesn't exist.
            </p>
            <Button className="mt-4" onClick={() => router.push("/")}>
              Back to Library
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Filter items by selected section, hide failed items from display, and apply high-yield filter
  const sectionItems = section === "all" ? items : items.filter((item) => item.section_id === section);
  const visibleItems = sectionItems.filter((item) => item.verification_status !== "failed");
  const filteredItems = highYieldOnly
    ? visibleItems.filter((item) => item.high_yield)
    : visibleItems;

  // Count statistics
  const verifiedCount = sectionItems.filter((item) => item.verification_status === "verified").length;
  const partialCount = sectionItems.filter((item) => item.verification_status === "partial").length;
  const totalCount = sectionItems.length;
  const isProcessing =
    document.status === "uploaded" ||
    document.status === "queued" ||
    document.status === "processing" ||
    document.status === "outline_ready";

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-3">
            <Button variant="ghost" size="sm" onClick={() => router.push("/")}>
              ← Library
            </Button>
            <div className="flex flex-col">
              <h1 className="text-lg font-semibold leading-tight">{document.title}</h1>
              <p className="text-xs text-muted-foreground">
                {document.page_count ? `${document.page_count} pages` : `Status: ${document.status}`}
              </p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <Button 
              variant={highYieldOnly ? "default" : "outline"}
              size="sm"
              onClick={() => handleHighYieldToggle(!highYieldOnly)}
            >
              High-yield only
            </Button>
            <Button variant="outline" size="sm" onClick={handleViewPdf}>
              <FileText className="mr-2 h-4 w-4" />
              View PDF
            </Button>
          </div>
        </div>
      </header>

      {/* Stats Bar */}
      <div className="border-b bg-muted/50">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-2">
          <div className="flex items-center gap-4 text-sm">
            <div className="flex items-center gap-1 text-green-600 dark:text-green-400">
              <div className="h-2 w-2 rounded-full bg-green-600" />
              {verifiedCount} verified
            </div>
            {partialCount > 0 && (
              <div className="flex items-center gap-1 text-amber-600 dark:text-amber-400">
                <div className="h-2 w-2 rounded-full bg-amber-600" />
                {partialCount} check source
              </div>
            )}
          </div>
          <p className="text-xs text-muted-foreground">
            {totalCount - verifiedCount - partialCount} hidden (failed verification)
          </p>
        </div>
      </div>

      {/* Main Content */}
      <main className="mx-auto max-w-6xl px-4 py-6">
        {document.status === "failed" && (
          <Card className="mb-6 border-red-500/50 bg-red-500/10">
            <CardContent className="flex items-start gap-3 py-4">
              <AlertCircle className="h-5 w-5 text-red-500 shrink-0 mt-0.5" />
              <div className="text-sm">
                <p className="font-medium text-red-400">Processing failed</p>
                <p className="text-xs text-muted-foreground mt-1">
                  {document.error || "Check the worker terminal logs for details."}
                </p>
              </div>
            </CardContent>
          </Card>
        )}

        {isProcessing && (
          <Card className="mb-6">
            <CardContent className="flex items-center gap-3 py-4">
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />
              <div className="text-sm">
                <p className="font-medium">Processing PDF ({document.status})</p>
                <p className="text-xs text-muted-foreground">
                  {progressMessage || "Your worker is extracting pages, building chunks, and synthesizing study items..."}
                </p>
              </div>
            </CardContent>
          </Card>
        )}

        <Tabs defaultValue="all" value={section} onValueChange={(v) => router.push(`/d/${id}?section=${v}`)}>
          <TabsList className="flex w-full flex-wrap justify-start gap-1.5 !h-auto p-1.5 mb-6">
            <TabsTrigger value="all" className="whitespace-nowrap">All Content</TabsTrigger>
            {sections.map((sec) => (
              <TabsTrigger key={sec.id} value={sec.id} className="whitespace-nowrap max-w-[220px] truncate">
                {sec.title}
              </TabsTrigger>
            ))}
          </TabsList>

          <TabsContent value={section} className="space-y-6">
            {/* Key Points */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Key Points</h2>
              <div className="grid gap-3">
                {filteredItems
                  .filter(item => item.kind === "key_point")
                  .map(item => (
                    <div key={item.id} className="rounded-lg border bg-card p-4">
                      <div className="flex items-start gap-3">
                        <div className="mt-1 rounded-full bg-primary/10 p-1">
                          <div className="h-2 w-2 rounded-full bg-primary" />
                        </div>
                        <div className="flex-1">
                          <p className="text-sm">{item.payload.text}</p>
                          {item.citations.length > 0 && (
                            <div className="mt-2 flex flex-wrap gap-1">
                              {item.citations.map((citation, i) => (
                                <span key={i} className="text-xs text-muted-foreground">
                                  p. {citation.page_pdf}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            </section>

            {/* Dosages */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Drug Dosages</h2>
              <div className="space-y-2">
                {filteredItems
                  .filter(item => item.kind === "dosage")
                  .map(item => (
                    <div key={item.id} className="rounded-lg border bg-card p-4">
                      <div className="flex flex-col gap-1">
                        <div className="flex items-center justify-between">
                          <h3 className="font-medium">{item.payload.drug}</h3>
                          {item.high_yield && (
                            <Badge variant="secondary">High-yield</Badge>
                          )}
                        </div>
                        <p className="text-sm text-muted-foreground">
                          {item.payload.indication}
                        </p>
                        <div className="mt-1 rounded-md bg-muted/50 p-2">
                          <p className="font-medium text-primary">
                            {item.payload.dose} {item.payload.route} {item.payload.frequency}
                          </p>
                        </div>
                        {item.payload.max_dose && (
                          <p className="text-xs text-muted-foreground">
                            Max: {item.payload.max_dose}
                          </p>
                        )}
                        <div className="mt-1 flex flex-wrap gap-1">
                          {item.citations.map((citation, i) => (
                            <span key={i} className="text-xs text-muted-foreground">
                              p. {citation.page_pdf}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            </section>

            {/* Lab Values */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Lab Values</h2>
              <div className="grid gap-2">
                {filteredItems
                  .filter(item => item.kind === "lab_value")
                  .map(item => (
                    <div key={item.id} className="grid grid-cols-[120px_1fr] gap-2 rounded-lg border bg-card p-3 sm:grid-cols-[150px_1fr]">
                      <div className="font-medium">{item.payload.test}</div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono">{item.payload.normal_range}</span>
                        <span className="text-xs text-muted-foreground">{item.payload.unit}</span>
                        {item.citations.length > 0 && (
                          <span className="text-xs text-muted-foreground">
                            p. {item.citations[0].page_pdf}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
              </div>
            </section>

            {/* Red Flags */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold text-destructive">Red Flags</h2>
              <div className="space-y-3">
                {filteredItems
                  .filter(item => item.kind === "red_flag")
                  .map(item => (
                    <div key={item.id} className="rounded-lg border border-destructive/20 bg-destructive/5 p-4">
                      <div className="flex items-start gap-3">
                        <AlertCircle className="mt-0.5 h-5 w-5 text-destructive" />
                        <div className="flex-1">
                          <h3 className="font-medium text-destructive">{item.payload.sign_or_symptom}</h3>
                          <p className="mt-1 text-sm text-destructive/80">{item.payload.why_it_matters}</p>
                          {item.payload.action && (
                            <p className="mt-2 text-sm font-medium text-destructive">
                              Action: {item.payload.action}
                            </p>
                          )}
                          <div className="mt-2 flex flex-wrap gap-1">
                            {item.citations.map((citation, i) => (
                              <span key={i} className="text-xs text-muted-foreground">
                                p. {citation.page_pdf}
                              </span>
                            ))}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            </section>

            {/* Mnemonics */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Mnemonics</h2>
              <div className="grid gap-3">
                {filteredItems
                  .filter(item => item.kind === "mnemonic")
                  .map(item => (
                    <div key={item.id} className="rounded-lg border bg-card p-4">
                      <div className="flex items-start gap-3">
                        <div className="mt-1 rounded-full bg-secondary p-1">
                          <span className="text-lg font-bold">💡</span>
                        </div>
                        <div className="flex-1">
                          <h3 className="font-medium">{item.payload.mnemonic}</h3>
                          <p className="mt-1 text-sm">{item.payload.expansion}</p>
                          <div className="mt-2 text-xs text-muted-foreground">
                            {item.tier === "source" ? "From source material" : "AI-derived"}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
              </div>
            </section>

            {/* Intuition */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Memory Stories</h2>
              <div className="space-y-3">
                {filteredItems
                  .filter(item => item.kind === "intuition")
                  .map(item => (
                    <div key={item.id} className="rounded-lg border-2 border-amber-200 bg-amber-50 p-4 dark:border-amber-900/50 dark:bg-amber-950/20">
                      <div className="mb-2 flex items-center gap-2">
                        <div className="rounded-md bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800 dark:bg-amber-900 dark:text-amber-200">
                          Do Not Quote in Exam
                        </div>
                        <span className="text-xs text-muted-foreground">{item.payload.title}</span>
                      </div>
                      <p className="text-sm leading-relaxed text-amber-950/80 dark:text-amber-100/80">
                        {item.payload.story}
                      </p>
                    </div>
                  ))}
              </div>
            </section>

            {/* Suggested Questions */}
            <section className="space-y-3">
              <h2 className="text-lg font-semibold">Suggested Questions</h2>
              <div className="grid gap-2 sm:grid-cols-2">
                {filteredItems
                  .filter(item => item.kind === "suggested_question")
                  .map(item => (
                    <Button 
                      key={item.id}
                      variant="outline"
                      className="justify-start text-left"
                      onClick={handleAskClick}
                    >
                      {item.payload.question}
                    </Button>
                  ))}
              </div>
            </section>
          </TabsContent>

          {/* Other tab content would go here */}
        </Tabs>

        {/* Footer */}
        <div className="mt-12 border-t pt-6">
          <div className="flex flex-col items-center gap-2 text-center">
            <p className="text-xs text-muted-foreground">
              Study aid only. Verify against your textbook and institutional
              protocols. Not for clinical decisions.
            </p>
            <div className="flex gap-4 text-xs text-muted-foreground">
              <button onClick={handleAskClick} className="flex items-center gap-1 hover:text-foreground">
                <MessageSquare className="h-3 w-3" />
                Ask questions
              </button>
              <button onClick={handleStudyClick} className="flex items-center gap-1 hover:text-foreground">
                <BookOpen className="h-3 w-3" />
                Study mode
              </button>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}