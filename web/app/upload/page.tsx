"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "@/lib/supabase";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Progress } from "@/components/ui/progress";
import { AlertCircle, ArrowLeft, FileText, Upload } from "lucide-react";

const MAX_FILE_SIZE_MB = 25;
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;

async function computeSha256Hex(file: File): Promise<string> {
  const buffer = await file.arrayBuffer();
  const hashBuffer = await crypto.subtle.digest("SHA-256", buffer);
  return Array.from(new Uint8Array(hashBuffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export default function UploadPage() {
  const router = useRouter();
  const [userId, setUserId] = useState<string | null>(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [statusText, setStatusText] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    supabase.auth.getSession().then(({ data: { session } }) => {
      if (!session) {
        router.replace("/login");
        return;
      }
      setUserId(session.user.id);
      setCheckingAuth(false);
    });
  }, [router]);

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    setError(null);
    const selected = e.target.files?.[0] ?? null;
    if (!selected) {
      setFile(null);
      return;
    }
    if (selected.type !== "application/pdf" && !selected.name.toLowerCase().endsWith(".pdf")) {
      setError("Please select a valid PDF file.");
      setFile(null);
      return;
    }
    if (selected.size > MAX_FILE_SIZE_BYTES) {
      setError(`File is too large. Maximum size is ${MAX_FILE_SIZE_MB} MB.`);
      setFile(null);
      return;
    }
    setFile(selected);
    if (!title.trim()) {
      setTitle(selected.name.replace(/\.pdf$/i, ""));
    }
  }

  async function handleUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file || !userId) return;

    setError(null);
    setUploading(true);
    setProgress(10);
    setStatusText("Hashing PDF...");

    try {
      const fileSha256 = await computeSha256Hex(file);
      const documentId = crypto.randomUUID();
      const storagePath = `${userId}/${documentId}.pdf`;
      const docTitle = title.trim() || file.name.replace(/\.pdf$/i, "");

      setProgress(35);
      setStatusText("Uploading PDF to storage...");

      const { error: uploadError } = await supabase.storage
        .from("pdfs")
        .upload(storagePath, file, {
          contentType: "application/pdf",
          upsert: false,
        });

      if (uploadError) {
        throw new Error(`Storage upload failed: ${uploadError.message}`);
      }

      setProgress(70);
      setStatusText("Creating document record...");

      const { error: docError } = await supabase.from("documents").insert({
        id: documentId,
        user_id: userId,
        title: docTitle,
        storage_path: storagePath,
        file_sha256: fileSha256,
        status: "queued",
      });

      if (docError) {
        await supabase.storage.from("pdfs").remove([storagePath]);
        if (docError.code === "23505") {
          throw new Error("You have already uploaded this exact PDF.");
        }
        throw new Error(`Failed to create document: ${docError.message}`);
      }

      setProgress(90);
      setStatusText("Queueing ingestion job...");

      const { error: jobError } = await supabase.from("jobs").insert({
        document_id: documentId,
        type: "ingest",
        status: "queued",
      });

      if (jobError) {
        throw new Error(`Failed to queue ingestion job: ${jobError.message}`);
      }

      // Best-effort trigger so the worker picks up the job immediately
      const workerUrl = process.env.NEXT_PUBLIC_WORKER_URL;
      if (workerUrl) {
        fetch(`${workerUrl}/jobs/poll`, { method: "POST" }).catch(() => {});
      }

      setProgress(100);
      setStatusText("Upload complete!");
      router.push(`/d/${documentId}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
      setProgress(0);
      setStatusText("");
    } finally {
      setUploading(false);
    }
  }

  if (checkingAuth) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <p className="text-sm text-muted-foreground">Loading...</p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background flex flex-col">
      <header className="border-b">
        <div className="mx-auto max-w-2xl px-4 py-3 flex items-center gap-2">
          <Button variant="ghost" size="sm" onClick={() => router.push("/")} disabled={uploading}>
            <ArrowLeft className="h-4 w-4 mr-1" />
            Back
          </Button>
          <span className="text-sm font-semibold">Upload PDF</span>
        </div>
      </header>

      <main className="flex-1 flex items-center justify-center px-4 py-12">
        <Card className="w-full max-w-lg">
          <CardHeader>
            <CardTitle className="text-xl flex items-center gap-2">
              <Upload className="h-5 w-5" />
              Upload Nursing PDF
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleUpload} className="space-y-5">
              {error && (
                <Alert variant="destructive">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              )}

              <div className="space-y-2">
                <Label htmlFor="pdf-file">PDF File (max {MAX_FILE_SIZE_MB} MB)</Label>
                <Input
                  id="pdf-file"
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={handleFileChange}
                  disabled={uploading}
                  required
                />
                {file && (
                  <p className="text-xs text-muted-foreground flex items-center gap-1.5">
                    <FileText className="h-3.5 w-3.5" />
                    {file.name} ({(file.size / (1024 * 1024)).toFixed(2)} MB)
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <Label htmlFor="doc-title">Document Title</Label>
                <Input
                  id="doc-title"
                  type="text"
                  placeholder="e.g., Pharmacology Chapter 4"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  disabled={uploading}
                  required
                />
              </div>

              {uploading && (
                <div className="space-y-2">
                  <Progress value={progress} />
                  <p className="text-xs text-muted-foreground">{statusText}</p>
                </div>
              )}

              <Button type="submit" className="w-full" disabled={!file || uploading}>
                {uploading ? "Uploading..." : "Upload & Start Processing"}
              </Button>
            </form>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
