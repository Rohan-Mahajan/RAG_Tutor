"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageChip } from "./PageChip";
import { SourceDrawer } from "./SourceDrawer";
import { useState } from "react";

interface MnemonicProps {
  mnemonic: string;
  expansion: string[];
  tier: "source" | "derived";
  citations?: Array<{ page_pdf: number; quote: string }>;
}

export function MnemonicCard({ mnemonic, expansion, tier, citations }: MnemonicProps) {
  const [sourceDrawer, setSourceDrawer] = useState<{
    quote: string;
    page: number;
  } | null>(null);

  const handlePageClick = (page: number) => {
    const citation = citations?.find(c => c.page_pdf === page);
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
            <CardTitle className="text-base">{mnemonic}</CardTitle>
            <Badge variant="secondary" className="text-xs">
              {tier === "source" ? "From source" : "AI-derived"}
            </Badge>
          </div>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="rounded-lg bg-muted/50 p-3">
            <p className="text-sm">{expansion}</p>
          </div>

          {citations && citations.length > 0 && (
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