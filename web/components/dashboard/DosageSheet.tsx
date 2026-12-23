"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageChip } from "./PageChip";
import { SourceDrawer } from "./SourceDrawer";
import { useState } from "react";

interface DosageProps {
  drug: string;
  indication: string;
  dose: string;
  route: string;
  frequency: string;
  max_dose?: string;
  nursing_considerations?: string;
  high_yield?: boolean;
  citations: Array<{ page_pdf: number; quote: string }>;
}

export function DosageSheet({ 
  drug, 
  indication, 
  dose, 
  route, 
  frequency, 
  max_dose, 
  nursing_considerations,
  high_yield = false,
  citations,
}: DosageProps) {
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
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">{drug}</CardTitle>
            {high_yield && (
              <Badge variant="secondary" className="text-xs">High-yield</Badge>
            )}
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="rounded-lg bg-primary/5 p-3">
            <p className="font-medium text-primary">{dose}</p>
            <p className="text-sm text-muted-foreground">
              {route} {frequency}
            </p>
          </div>

          <div className="grid gap-2 text-sm">
            {indication && (
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Indication:</span>
                <span>{indication}</span>
              </div>
            )}
            {max_dose && (
              <div className="flex items-center justify-between">
                <span className="text-muted-foreground">Max dose:</span>
                <span className="font-medium">{max_dose}</span>
              </div>
            )}
            {nursing_considerations && (
              <div className="flex items-start justify-between">
                <span className="text-muted-foreground">Nursing:</span>
                <span className="text-muted-foreground">{nursing_considerations}</span>
              </div>
            )}
          </div>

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