"use client";

import { useRouter } from "next/navigation";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { createClient } from "@/lib/supabase/client";
import {
  hasPdfMagic,
  maxPdfMb,
  readMagicBytes,
  sha256Hex,
  validatePdf,
} from "@/lib/upload";

type Props = {
  userId: string;
};

export function UploadCard({ userId }: Props) {
  const router = useRouter();
  const inputRef = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleFile(file: File) {
    setError(null);
    setMessage(null);

    const validation = validatePdf(file);
    if (validation) {
      setError(validation);
      return;
    }

    setBusy(true);
    try {
      if (!hasPdfMagic(await readMagicBytes(file))) {
        setError("This file is not a real PDF.");
        return;
      }

      const buffer = await file.arrayBuffer();
      const hash = await sha256Hex(buffer);
      const supabase = createClient();

      // Duplicate check: same hash for this user means the file already exists.
      const { data: existing, error: existingError } = await supabase
        .from("documents")
        .select("id")
        .eq("file_sha256", hash)
        .maybeSingle();
      if (existingError) throw existingError;
      if (existing) {
        setMessage("You already uploaded this PDF. Opening the old copy.");
        router.push(`/d/${existing.id}`);
        return;
      }

      const documentId = crypto.randomUUID();
      const storagePath = `${userId}/${documentId}.pdf`;

      setMessage("Uploading the PDF...");
      const { data: signed, error: signError } = await supabase.storage
        .from("pdfs")
        .createSignedUploadUrl(storagePath);
      if (signError) throw signError;

      const { error: uploadError } = await supabase.storage
        .from("pdfs")
        .uploadToSignedUrl(storagePath, signed.token, buffer, {
          contentType: "application/pdf",
        });
      if (uploadError) throw uploadError;

      setMessage("Saving the document...");
      const title = file.name.replace(/\.pdf$/i, "") || "Untitled PDF";
      const { error: documentError } = await supabase.from("documents").insert({
        id: documentId,
        user_id: userId,
        title,
        storage_path: storagePath,
        file_sha256: hash,
        status: "queued",
      });
      if (documentError) {
        // Another tab or device may have uploaded the same file at the same time.
        if (documentError.code === "23505") {
          await supabase.storage.from("pdfs").remove([storagePath]);
          const { data: old } = await supabase
            .from("documents")
            .select("id")
            .eq("file_sha256", hash)
            .maybeSingle();
          if (old) {
            setMessage("You already uploaded this PDF. Opening the old copy.");
            router.push(`/d/${old.id}`);
            return;
          }
        }
        await supabase.storage.from("pdfs").remove([storagePath]);
        throw documentError;
      }

      const { error: jobError } = await supabase.from("jobs").insert({
        document_id: documentId,
        type: "ingest",
        status: "queued",
      });
      if (jobError) {
        await supabase.storage.from("pdfs").remove([storagePath]);
        await supabase.from("documents").delete().eq("id", documentId);
        throw jobError;
      }

      setMessage("PDF uploaded. Opening the document...");
      router.push(`/d/${documentId}`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upload a PDF</CardTitle>
        <CardDescription>
          PDF only, up to {maxPdfMb()} MB. The same PDF is stored once.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (file) void handleFile(file);
          }}
        />
        <div>
          <Button
            disabled={busy}
            onClick={() => inputRef.current?.click()}
          >
            {busy ? "Working..." : "Choose PDF"}
          </Button>
        </div>
        {message ? (
          <p className="text-sm text-muted-foreground">{message}</p>
        ) : null}
        {error ? <p className="text-sm text-destructive">{error}</p> : null}
      </CardContent>
    </Card>
  );
}
