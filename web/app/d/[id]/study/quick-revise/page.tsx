"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { CheckCircle, RotateCcw } from "lucide-react";

interface Flashcard {
  id: string;
  front: string;
  back: string;
  page_pdf: number;
}

export default function QuickRevisePage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [showBack, setShowBack] = useState(false);
  const [completed, setCompleted] = useState(false);

  // Placeholder flashcards - would come from database in production
  const flashcards: Flashcard[] = [
    {
      id: "1",
      front: "What is the standard dose of Amoxicillin for bacterial infections?",
      back: "500 mg orally every 8 hours",
      page_pdf: 45,
    },
    {
      id: "2",
      front: "What is the normal range for hemoglobin in adult females?",
      back: "12.0-15.5 g/dL",
      page_pdf: 67,
    },
    {
      id: "3",
      front: "Why is chest pain a red flag?",
      back: "It could indicate a cardiac event - seek immediate medical attention",
      page_pdf: 89,
    },
  ];

  const handleCardFlip = () => {
    setShowBack(!showBack);
  };

  const handleNext = () => {
    if (currentCardIndex < flashcards.length - 1) {
      setCurrentCardIndex(currentCardIndex + 1);
      setShowBack(false);
    } else {
      setCompleted(true);
    }
  };

  const handleBack = () => {
    router.push(`/d/${params.id}/study`);
  };

  if (completed) {
    return (
      <div className="min-h-screen bg-background">
        <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur">
          <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
            <Button variant="ghost" size="sm" onClick={handleBack}>
              Back to Study Mode
            </Button>
            <h1 className="text-lg font-semibold">Quick Revise Complete!</h1>
          </div>
        </header>
        
        <main className="mx-auto max-w-2xl px-4 py-12">
          <Card className="text-center">
            <CardContent className="pt-10">
              <div className="mx-auto mb-6 flex h-20 w-20 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
                <CheckCircle className="h-10 w-10 text-green-600 dark:text-green-400" />
              </div>
              
              <h2 className="text-2xl font-bold">Great job!</h2>
              <p className="mt-2 text-muted-foreground">
                You completed {flashcards.length} flashcards
              </p>
              
              <div className="mt-8 space-y-3">
                <Button onClick={() => {
                  setCurrentCardIndex(0);
                  setShowBack(false);
                  setCompleted(false);
                }}>
                  <RotateCcw className="mr-2 h-4 w-4" />
                  Revise Again
                </Button>
                <Button variant="outline" onClick={handleBack}>
                  Back to Study Mode
                </Button>
              </div>
            </CardContent>
          </Card>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
          <Button variant="ghost" size="sm" onClick={handleBack}>
            ← Back to Study
          </Button>
          <div className="flex items-center gap-2">
            <span className="text-sm text-muted-foreground">
              Card {currentCardIndex + 1} of {flashcards.length}
            </span>
          </div>
          <div className="w-16" /> {/* Spacer */}
        </div>
      </header>

      <main className="mx-auto max-w-2xl px-4 py-6">
        <Card className="min-h-[300px] flex flex-col items-center justify-center">
          <CardContent className="pt-8 text-center w-full">
            <div className="mb-4">
              <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                Quick Revise Mode
              </span>
            </div>
            
            <div className="min-h-[150px] flex items-center justify-center">
              <p className="text-lg font-medium leading-relaxed">
                {flashcards[currentCardIndex].front}
              </p>
            </div>
            
            {!showBack && (
              <Button className="mt-6" onClick={handleCardFlip}>
                Show Answer
              </Button>
            )}
          </CardContent>
        </Card>

        {showBack && (
          <Card className="min-h-[200px]">
            <CardContent className="pt-6">
              <div className="mb-4">
                <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Answer
                </span>
              </div>
              
              <div className="min-h-[80px] flex items-center justify-center">
                <p className="text-lg font-medium leading-relaxed">
                  {flashcards[currentCardIndex].back}
                </p>
              </div>
              
              <div className="mt-4 flex items-center justify-center gap-4 text-sm text-muted-foreground">
                <span>Source: p. {flashcards[currentCardIndex].page_pdf}</span>
              </div>

              <div className="mt-6 flex justify-center">
                <Button onClick={handleNext}>
                  Next Card
                </Button>
              </div>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}