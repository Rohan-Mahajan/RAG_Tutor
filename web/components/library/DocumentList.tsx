import Link from "next/link";

import { DeleteDocumentButton } from "@/components/documents/DeleteDocumentButton";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { STATUS_LABELS, type DocumentRow } from "@/lib/types";

type Props = {
  documents: DocumentRow[];
};

export function DocumentList({ documents }: Props) {
  if (documents.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Library</CardTitle>
          <CardDescription>
            No PDFs yet. Upload your first topic PDF to start.
          </CardDescription>
        </CardHeader>
      </Card>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {documents.map((doc) => (
        <Card key={doc.id}>
          <CardHeader>
            <div className="flex flex-wrap items-center gap-2">
              <CardTitle className="text-base">
                <Link href={`/d/${doc.id}`} className="hover:underline">
                  {doc.title}
                </Link>
              </CardTitle>
              <Badge variant={doc.status === "failed" ? "destructive" : "secondary"}>
                {STATUS_LABELS[doc.status] ?? doc.status}
              </Badge>
            </div>
            <CardDescription>
              {doc.page_count ? `${doc.page_count} pages` : "Page count after processing"}
              {doc.error ? ` - ${doc.error}` : ""}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex items-center justify-between gap-3">
            <Link href={`/d/${doc.id}`} className="text-sm text-primary hover:underline">
              Open document
            </Link>
            <DeleteDocumentButton
              documentId={doc.id}
              title={doc.title}
              storagePath={doc.storage_path}
            />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
