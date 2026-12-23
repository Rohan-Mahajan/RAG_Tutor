"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Card, CardContent } from "@/components/ui/card";
import { FileText, ChevronLeft } from "lucide-react";

interface SourceDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  quote: string;
  pageLabel?: string;
  pdfIndex: number;
  onOpenPdf: (page: number) => void;
}

export function SourceDrawer({
  isOpen,
  onClose,
  quote,
  pageLabel,
  pdfIndex,
  onOpenPdf,
}: SourceDrawerProps) {
  return (
    <Sheet open={isOpen} onOpenChange={onClose}>
      <SheetContent side="bottom" className="h-[80vh] sm:h-[60vh]">
        <SheetHeader className="flex flex-row items-center justify-between">
          <div>
            <SheetTitle>Source</SheetTitle>
            <SheetDescription>
              {pageLabel ? `Page ${pageLabel} (PDF index: ${pdfIndex})` : `Page ${pdfIndex}`}
            </SheetDescription>
          </div>
          <Button variant="ghost" size="sm" onClick={onClose}>
            <ChevronLeft className="h-4 w-4" />
          </Button>
        </SheetHeader>

        <div className="mt-4 space-y-4">
          <Card>
            <CardContent className="pt-6">
              <div className="mb-2 flex items-center gap-2 text-xs text-muted-foreground">
                <FileText className="h-4 w-4" />
                <span>Verbatim quote from page {pdfIndex}</span>
              </div>
              
              <blockquote className="rounded-lg bg-muted/50 p-4">
                <p className="text-base italic leading-relaxed">
                  "{quote}"
                </p>
              </blockquote>

              <div className="mt-4 flex justify-end">
                <Button onClick={() => onOpenPdf(pdfIndex)}>
                  Open page in PDF
                </Button>
              </div>
            </CardContent>
          </Card>

          <p className="text-xs text-muted-foreground">
            This quote has been verified to exist on the cited page.
          </p>
        </div>
      </SheetContent>
    </Sheet>
  );
}