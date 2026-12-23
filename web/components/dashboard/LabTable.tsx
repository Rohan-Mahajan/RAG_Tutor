"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { PageChip } from "./PageChip";
import { SourceDrawer } from "./SourceDrawer";
import { useState } from "react";

interface LabValueProps {
  test: string;
  normal_range: string;
  unit: string;
  significance?: string;
  citations: Array<{ page_pdf: number; quote: string }>;
}

export function LabTable({ test, normal_range, unit, significance, citations }: LabValueProps) {
  const [sourceDrawer, setSourceDrawer] = useState<{
    quote: string;
    page: number;
  } | null>(null);

  const handlePageClick = (page: number) => {
    const citation = citations.find(c => c.page_pdf === page);
    if (citation) {
      setSourceDrawer({
        quote: citation.quote,
        page,
      });
    }
  };

  const handleCloseSourceDrawer = () => {
    setSourceDrawer(null);
  };

  return (
    <>
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-base">{test}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid grid-cols-[100px_1fr] gap-2 rounded-lg bg-muted/50 p-3">
            <span className="text-sm font-medium">Normal Range:</span>
            <div className="font-mono text-sm">
              {normal_range} <span className="text-muted-foreground">{unit}</span>
            </div>
          </div>

          {significance && (
            <p className="text-sm text-muted-foreground">
              {significance}
            </p>
          )}

          {citations.length > 0 && (
            <div className="flex flex-wrap gap-1 pt-2 border-t">
              {citations.map((citation, i) => (
                <span key={i}>
                  <PageChip
                    page={citation.page_pdf}
                    onOpenSource={handlePageClick}
                  />
                </span>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {sourceDrawer && (
        <SourceDrawer
          isOpen={!!sourceDrawer}
          onClose={handleCloseSourceDrawer}
          quote={sourceDrawer.quote}
          pdfIndex={sourceDrawer.page}
          onOpenPdf={() => {}} // Will be implemented
          pageLabel={`Page ${sourceDrawer.page}`}
        />
      )}
    </>
  );
}