/** Client-side PDF checks and hashing for the upload flow (spec Phase 2). */

export const DEFAULT_MAX_PDF_MB = 25;

export function maxPdfMb(): number {
  const raw = Number(process.env.NEXT_PUBLIC_MAX_PDF_MB);
  return Number.isFinite(raw) && raw > 0 ? raw : DEFAULT_MAX_PDF_MB;
}

/** Check type and size before reading the file. Returns an error text or null. */
export function validatePdf(file: File, maxMb: number = maxPdfMb()): string | null {
  if (file.type !== "application/pdf") {
    return "Only PDF files are allowed.";
  }
  if (file.size === 0) {
    return "This file is empty.";
  }
  if (file.size > maxMb * 1024 * 1024) {
    return `This file is larger than ${maxMb} MB.`;
  }
  return null;
}

/** True when the bytes start with the PDF signature "%PDF-". */
export function hasPdfMagic(bytes: Uint8Array): boolean {
  const magic = [0x25, 0x50, 0x44, 0x46, 0x2d]; // %PDF-
  if (bytes.length < magic.length) return false;
  return magic.every((byte, index) => bytes[index] === byte);
}

/** SHA-256 of a buffer as lowercase hex (browser crypto.subtle). */
export async function sha256Hex(buffer: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  return Array.from(new Uint8Array(digest))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

/** Read the first bytes of a file for the magic-byte check. */
export async function readMagicBytes(file: File): Promise<Uint8Array> {
  const head = await file.slice(0, 5).arrayBuffer();
  return new Uint8Array(head);
}
