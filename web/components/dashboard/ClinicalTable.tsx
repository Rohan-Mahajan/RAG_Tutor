"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PageChip } from "./PageChip";
import { SourceDrawer } from "./SourceDrawer";
import { useState } from "react";

interface ClinicalTableProps {
  title: string;
  columns: string[];
  rows: Array<{
    cells: string[];
    citations?: Array<{ page_pdf: number; quote: string }>;
  }>;
  tier?: "source" | "derived";
}

export function ClinicalTable({ title, columns, rows, tier = "source" }: ClinicalTableProps) {
  const [sourceDrawer, setSourceDrawer] = useState<{
    quote: string;
    page: number;
  } | null>(null);

  const handlePageClick = (page: number) => {
    // Find citation for this page
    // In production, this would find the specific citation
    setSourceDrawer({
      quote: "Verbatim quote would appear here",
      page,
    });
  };

  const handleCloseSourceDrawer = () => {
    setSourceDrawer(null);
  };

  return (
    <>
      <Card>
        <CardHeader className="pb-2">
          <div className="flex items-center justify-between">
            <CardTitle className="text-base">{title}</CardTitle>
            {tier === "derived" && (
              <Badge variant="secondary" className="text-xs">Derived</Badge>
            )}
          </div>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="border-b bg-muted/50">
                <tr>
                  {columns.map((col, i) => (
                    <th key={i} className="px-3 py-2 text-left font-medium">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y">
                {rows.map((row, rowIndex) => (
                  <tr key={rowIndex} className="group hover:bg-muted/30">
                    {row.cells.map((cell, cellIndex) => (
                      <td key={cellIndex} className="px-3 py-2">
                        {cell}
                      </td>
                    ))}
                    {row.citations && row.citations.length > 0 && (
                      <td className="px-3 py-2">
                        {row.citations.map((citation, citeIndex) => (
                          <span key={citeIndex} className="ml-1">
                            <PageChip
                              page={citation.page_pdf}
                              onOpenSource={handlePageClick}
                            />
                          </span>
                        ))}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {rows.length === 0 && (
            <p className="text-sm text-muted-foreground">No data available</p>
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