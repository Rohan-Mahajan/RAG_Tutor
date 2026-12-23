"use client";

import { AlertCircle } from "lucide-react";
import { Card } from "@/components/ui/card";
import { PageChip } from "./PageChip";
import { SourceDrawer } from "./SourceDrawer";
import { useState } from "react";

interface RedFlagProps {
  sign_or_symptom: string;
  why_it_matters: string;
  action?: string;
  citations: Array<{ page_pdf: number; quote: string }>;
}

export function RedFlagCallout({ sign_or_symptom, why_it_matters, action, citations }: RedFlagProps) {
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
      <Card className="border-destructive/20 bg-destructive/5">
        <div className="flex gap-3 p-4">
          <AlertCircle className="mt-0.5 h-5 w-5 text-destructive flex-shrink-0" />
          <div className="flex-1">
            <h3 className="font-medium text-destructive">{sign_or_symptom}</h3>
            <p className="mt-1 text-sm text-destructive/80">{why_it_matters}</p>
            
            {action && (
              <div className="mt-3 rounded-md bg-destructive/10 p-2">
                <span className="text-xs font-semibold uppercase tracking-wide text-destructive/70">
                  Action
                </span>
                <p className="mt-1 text-sm text-destructive font-medium">{action}</p>
              </div>
            )}

            {citations.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1">
                {citations.map((citation, i) => (
                  <span key={i}>
                    <PageChip
                      page={citation.page_pdf}
                      onOpenSource={handlePageClick}
                      variant="warning"
                      warningText="Check source"
                    />
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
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