import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

const pieces = [
  { name: "Web app", detail: "Next.js skeleton, dark theme by default." },
  {
    name: "Worker",
    detail: "FastAPI service with GET /health, ready for Render Free.",
  },
  {
    name: "Next step",
    detail: "Phase 1: test PDF text and OCR extraction on sample files.",
  },
];

export default function Home() {
  return (
    <main className="mx-auto flex w-full max-w-2xl flex-1 flex-col gap-6 px-4 py-10">
      <header className="flex flex-col gap-2">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">NurseDeck</h1>
          <Badge variant="secondary">Phase 0 skeleton</Badge>
        </div>
        <p className="text-sm text-muted-foreground">
          A study aid for nursing exams. Upload a PDF, get a verified revision
          sheet, and ask questions from it.
        </p>
      </header>

      <div className="flex flex-col gap-3">
        {pieces.map((piece) => (
          <Card key={piece.name}>
            <CardHeader>
              <CardTitle className="text-base">{piece.name}</CardTitle>
            </CardHeader>
            <CardContent className="text-sm text-muted-foreground">
              {piece.detail}
            </CardContent>
          </Card>
        ))}
      </div>

      <p className="text-xs text-muted-foreground">
        Study aid only. Verify against your textbook and institutional
        protocols. Not for clinical decisions.
      </p>
    </main>
  );
}
