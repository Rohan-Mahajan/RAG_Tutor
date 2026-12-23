"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { FileText, Plus, Calendar } from "lucide-react";

interface Document {
  id: string;
  title: string;
  page_count: number;
  status: "ready" | "processing" | "failed";
  due_flashcards: number;
}

export default function LibraryPage() {
  const router = useRouter();
  const [documents, setDocuments] = useState<Document[]>([
    {
      id: "1",
      title: "Cardiovascular Pharmacology",
      page_count: 120,
      status: "ready",
      due_flashcards: 5,
    },
    {
      id: "2",
      title: "Pathophysiology of Disease",
      page_count: 180,
      status: "ready",
      due_flashcards: 12,
    },
    {
      id: "3",
      title: "Medical Terminology",
      page_count: 80,
      status: "ready",
      due_flashcards: 0,
    },
  ]);

  const handleOpenDocument = (id: string) => {
    router.push(`/d/${id}`);
  };

  const handleViewFlashcards = (id: string) => {
    router.push(`/d/${id}/study`);
  };

  const handleUpload = () => {
    // In production, this would open the upload dialog
    alert("Upload feature coming soon!");
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3">
          <h1 className="text-lg font-semibold">My Documents</h1>
          <Button onClick={handleUpload}>
            <Plus className="mr-2 h-4 w-4" />
            Upload PDF
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {documents.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-20">
            <div className="rounded-full bg-muted p-6">
              <FileText className="h-12 w-12 text-muted-foreground" />
            </div>
            <h2 className="mt-4 text-xl font-semibold">No documents yet</h2>
            <p className="mt-2 text-muted-foreground">
              Upload a PDF to get started with your nursing exam prep
            </p>
            <Button className="mt-6" onClick={handleUpload}>
              <Plus className="mr-2 h-4 w-4" />
              Upload PDF
            </Button>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {documents.map((doc) => (
              <Card key={doc.id} className="flex flex-col">
                <CardHeader>
                  <CardTitle className="line-clamp-1 text-base">{doc.title}</CardTitle>
                  <div className="flex items-center justify-between mt-2">
                    <span className="text-xs text-muted-foreground">{doc.page_count} pages</span>
                    {doc.status === "processing" && (
                      <Badge variant="secondary" className="animate-pulse">
                        Processing...
                      </Badge>
                    )}
                    {doc.status === "ready" && (
                      <Badge variant="outline" className="text-green-600 dark:text-green-400">
                        Ready
                      </Badge>
                    )}
                  </div>
                </CardHeader>
                <CardContent className="mt-auto space-y-3">
                  {/* Due flashcards count */}
                  {doc.due_flashcards > 0 && (
                    <div className="flex items-center gap-2 rounded-lg bg-amber-50 p-3 text-sm dark:bg-amber-950/20">
                      <Calendar className="h-4 w-4 text-amber-600 dark:text-amber-500" />
                      <span>
                        <span className="font-semibold text-amber-700 dark:text-amber-400">
                          {doc.due_flashcards}
                        </span>
                        {" flashcards due today"}
                      </span>
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-2">
                    <Button variant="outline" onClick={() => handleOpenDocument(doc.id)}>
                      Open
                    </Button>
                    <Button onClick={() => handleViewFlashcards(doc.id)}>
                      {doc.due_flashcards > 0 ? "Review Due" : "Study"}
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}