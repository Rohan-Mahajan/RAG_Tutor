"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ArrowLeft, ChevronLeft, ChevronRight, ZoomIn, ZoomOut, X } from "lucide-react";
import dynamic from "next/dynamic";

// Dynamically import react-pdf to avoid SSR issues
const PDFViewer = dynamic(() => import("react-pdf").then((mod) => mod.Document), {
  ssr: false,
  loading: () => (
    <div className="flex h-96 items-center justify-center">
      <div className="animate-spin rounded-full border-4 border-primary border-t-transparent" />
    </div>
  ),
});

export default function PDFPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [currentPage, setCurrentPage] = useState(1);
  const [scale, setScale] = useState(1);
  const [numPages, setNumPages] = useState(1);
  const [loading, setLoading] = useState(true);

  const handleBack = () => {
    router.push(`/d/${params.id}`);
  };

  const handlePageChange = (direction: "prev" | "next") => {
    if (direction === "prev" && currentPage > 1) {
      setCurrentPage(currentPage - 1);
    } else if (direction === "next" && currentPage < numPages) {
      setCurrentPage(currentPage + 1);
    }
  };

  const handleZoomIn = () => {
    setScale(prev => Math.min(prev + 0.25, 2));
  };

  const handleZoomOut = () => {
    setScale(prev => Math.max(prev - 0.25, 0.5));
  };

  const onDocumentLoadSuccess = ({ numPages }: { numPages: number }) => {
    setNumPages(numPages);
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3">
          <Button variant="ghost" size="sm" onClick={handleBack}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Dashboard
          </Button>
          <div className="flex items-center gap-2">
            <div className="text-sm font-medium">
              Page {currentPage} of {numPages}
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="sm" onClick={handleZoomOut}>
              <ZoomOut className="h-4 w-4" />
            </Button>
            <span className="text-xs w-12 text-center">{Math.round(scale * 100)}%</span>
            <Button variant="ghost" size="sm" onClick={handleZoomIn}>
              <ZoomIn className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="mx-auto flex max-w-5xl flex-1 flex-col items-center justify-center px-4 py-6">
        {loading ? (
          <div className="flex h-96 flex-col items-center justify-center gap-4">
            <div className="animate-spin rounded-full border-4 border-primary border-t-transparent" />
            <p className="text-muted-foreground">Loading PDF...</p>
          </div>
        ) : (
          <Card className="w-full max-w-4xl">
            <CardHeader className="pb-2">
              <CardTitle className="text-base">PDF Viewer</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col items-center">
              {/* Document container */}
              <div className="h-[600px] w-full overflow-y-auto rounded-lg border bg-muted/30 p-4">
                {/* Placeholder for react-pdf viewer */}
                {/* In production, this would be:
                <Document
                  file={`/api/documents/${params.id}/pdf`}
                  onLoadSuccess={onDocumentLoadSuccess}
                  loading={<div>Loading...</div>}
                >
                  <Page
                    pageNumber={currentPage}
                    scale={scale}
                    renderTextLayer={true}
                    renderAnnotationLayer={true}
                  />
                </Document>
                */}
                
                <div className="flex h-full flex-col items-center justify-center gap-4">
                  <div className="rounded-lg bg-muted p-6 text-center">
                    <p className="text-lg font-medium">PDF Viewer</p>
                    <p className="text-sm text-muted-foreground">
                      The PDF viewer will be integrated here with react-pdf
                    </p>
                  </div>
                  
                  <div className="flex gap-2">
                    <Button variant="outline" onClick={() => handlePageChange("prev")} disabled={currentPage === 1}>
                      <ChevronLeft className="mr-2 h-4 w-4" />
                      Previous
                    </Button>
                    <Button variant="outline" onClick={() => handlePageChange("next")} disabled={currentPage === numPages}>
                      Next
                      <ChevronRight className="ml-2 h-4 w-4" />
                    </Button>
                  </div>
                  
                  <div className="flex items-center gap-2">
                    <Button variant="ghost" size="sm" onClick={handleZoomOut} disabled={scale <= 0.5}>
                      <ZoomOut className="h-4 w-4" />
                    </Button>
                    <span className="text-xs w-12 text-center">{Math.round(scale * 100)}%</span>
                    <Button variant="ghost" size="sm" onClick={handleZoomIn} disabled={scale >= 2}>
                      <ZoomIn className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>

              {/* Navigation controls */}
              <div className="mt-4 flex items-center justify-center gap-4 text-sm text-muted-foreground">
                <span>Page {currentPage} of {numPages}</span>
                <div className="flex gap-2">
                  <Button variant="ghost" size="sm" onClick={() => handlePageChange("prev")} disabled={currentPage === 1}>
                    <ChevronLeft className="mr-2 h-4 w-4" />
                    Prev
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => handlePageChange("next")} disabled={currentPage === numPages}>
                    Next
                    <ChevronRight className="ml-2 h-4 w-4" />
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}