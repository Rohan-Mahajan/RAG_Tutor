"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ArrowLeft, RotateCcw, CheckCircle, XCircle } from "lucide-react";

interface Flashcard {
  id: string;
  front: string;
  back: string;
  page_pdf: number;
  due_at: string | null;
  interval_days: number;
}

export default function SectionFlashcardsPage({ params }: { params: { id: string; section: string } }) {
  const router = useRouter();
  const [currentCardIndex, setCurrentCardIndex] = useState(0);
  const [showFlashcardBack, setShowFlashcardBack] = useState(false);
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [loading, setLoading] = useState(true);

  const handleBack = () => {
    router.push(`/d/${params.id}/study`);
  };

  // Placeholder data - would come from API in production
  const sectionFlashcards: Flashcard[] = [
    {
      id: "1",
      front: "What is the standard dose of Amoxicillin for bacterial infections?",
      back: "500 mg orally every 8 hours",
      page_pdf: 45,
      due_at: null,
      interval_days: 0,
    },
    {
      id: "2",
      front: "What is the normal range for hemoglobin in adult females?",
      back: "12.0-15.5 g/dL",
      page_pdf: 67,
      due_at: null,
      interval_days: 0,
    },
  ];

  const handleFlashcardFlip = () => {
    setShowFlashcardBack(!showFlashcardBack);
  };

  const handleCardRating = (rating: "again" | "got-it") => {
    // In production, this would update the card's interval using SRS algorithm
    const updatedCards = [...cards];
    const currentCard = updatedCards[currentCardIndex];
    
    if (rating === "got-it") {
      currentCard.interval_days = Math.max(1, currentCard.interval_days * 2);
    } else {
      currentCard.interval_days = 0;
    }
    
    setCards(updatedCards);
    
    // Move to next card
    if (currentCardIndex < cards.length - 1) {
      setCurrentCardIndex(currentCardIndex + 1);
      setShowFlashcardBack(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
          <Button variant="ghost" size="sm" onClick={handleBack}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Study
          </Button>
          <h1 className="text-lg font-semibold">Flashcards: {params.section}</h1>
          <div className="w-16" /> {/* Spacer */}
        </div>
      </header>

      <main className="mx-auto max-w-2xl px-4 py-6">
        {loading ? (
          <div className="flex h-64 items-center justify-center">
            <div className="animate-spin rounded-full border-4 border-primary border-t-transparent" />
            <p className="ml-4 text-muted-foreground">Loading flashcards...</p>
          </div>
        ) : (
          <div className="space-y-6">
            {sectionFlashcards.length > 0 ? (
              <>
                <div className="flex items-center justify-between">
                  <p className="text-sm text-muted-foreground">
                    Card {currentCardIndex + 1} of {sectionFlashcards.length}
                  </p>
                  {sectionFlashcards[currentCardIndex].interval_days > 0 && (
                    <Badge variant="secondary">
                      Review in {sectionFlashcards[currentCardIndex].interval_days} days
                    </Badge>
                  )}
                </div>

                <Card className="min-h-[300px] flex flex-col items-center justify-center">
                  <CardContent className="pt-8 text-center w-full">
                    <div className="mb-4">
                      <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Front
                      </span>
                    </div>
                    
                    <div className="min-h-[150px] flex items-center justify-center">
                      <p className="text-lg font-medium leading-relaxed">
                        {sectionFlashcards[currentCardIndex].front}
                      </p>
                    </div>
                    
                    {!showFlashcardBack && (
                      <Button className="mt-6" onClick={handleFlashcardFlip}>
                        Show Answer
                      </Button>
                    )}
                  </CardContent>
                </Card>

                {showFlashcardBack && (
                  <Card className="min-h-[200px]">
                    <CardContent className="pt-6">
                      <div className="mb-4">
                        <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                          Back
                        </span>
                      </div>
                      
                      <div className="min-h-[80px] flex items-center justify-center">
                        <p className="text-lg font-medium leading-relaxed">
                          {sectionFlashcards[currentCardIndex].back}
                        </p>
                      </div>
                      
                      <div className="mt-4 flex items-center justify-center gap-4 text-sm text-muted-foreground">
                        <span>Source: p. {sectionFlashcards[currentCardIndex].page_pdf}</span>
                      </div>

                      <div className="mt-6 flex justify-center gap-3">
                        <Button variant="destructive" onClick={() => handleCardRating("again")}>
                          <XCircle className="mr-2 h-4 w-4" />
                          Again
                        </Button>
                        <Button variant="default" onClick={() => handleCardRating("got-it")}>
                          <CheckCircle className="mr-2 h-4 w-4" />
                          Got It
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                )}
              </>
            ) : (
              <Card>
                <CardContent className="pt-10 text-center">
                  <p className="text-muted-foreground">No flashcards available for this section yet.</p>
                  <Button className="mt-4" onClick={handleBack}>
                    Back to Study
                  </Button>
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </main>
    </div>
  );
}