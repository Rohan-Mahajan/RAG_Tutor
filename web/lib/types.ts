/** Shared row types for the web app (subset of the database columns it reads). */

export type DocumentStatus =
  | "uploaded"
  | "queued"
  | "processing"
  | "outline_ready"
  | "ready"
  | "failed";

export type DocumentRow = {
  id: string;
  title: string;
  storage_path: string;
  status: DocumentStatus;
  page_count: number | null;
  error: string | null;
  created_at: string;
};

export const STATUS_LABELS: Record<DocumentStatus, string> = {
  uploaded: "Uploaded",
  queued: "Queued",
  processing: "Processing",
  outline_ready: "Outline ready",
  ready: "Ready",
  failed: "Failed",
};
