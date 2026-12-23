"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { BookOpen, ArrowLeft, RotateCcw, CheckCircle, XCircle } from "lucide-react";

interface Flashcard {
  id: string;
  front: string;
  back: string;
  page_pdf: number;
  due_at: string | null;
  interval_days: number;
}

interface QuizQuestion {
  id: string;
  question: string;
  options: string[];
  correctAnswer: string;
  page_pdf: number;
}

export default function StudyPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [mode, setMode] = useState<"flashcards" | "quiz" | "quiz-complete">("flashcards");
  const [currentFlashcardIndex, setCurrentFlashcardIndex] = useState(0);
  const [showFlashcardBack, setShowFlashcardBack] = useState(false);
  const [quizScore, setQuizScore] = useState(0);
  const [quizQuestionIndex, setQuizQuestionIndex] = useState(0);
  const [quizAnswered, setQuizAnswered] = useState(false);

  const flashcards: Flashcard[] = [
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
    {
      id: "3",
      front: "Why is chest pain a red flag?",
      back: "It could indicate a cardiac event - seek immediate medical attention",
      page_pdf: 89,
      due_at: null,
      interval_days: 0,
    },
  ];

  const quizQuestions: QuizQuestion[] = [
    {
      id: "1",
      question: "What is the standard dose of Amoxicillin for bacterial infections?",
      options: ["250 mg every 12 hours", "500 mg every 8 hours", "1000 mg every 24 hours", "750 mg every 6 hours"],
      correctAnswer: "500 mg every 8 hours",
      page_pdf: 45,
    },
    {
      id: "2",
      question: "What is the normal range for hemoglobin in adult females?",
      options: ["10.0-13.0 g/dL", "12.0-15.5 g/dL", "14.0-17.5 g/dL", "8.0-12.0 g/dL"],
      correctAnswer: "12.0-15.5 g/dL",
      page_pdf: 67,
    },
  ];

  const handleBack = () => {
    router.push(`/d/${params.id}`);
  };

  const handleFlashcardFlip = () => {
    setShowFlashcardBack(!showFlashcardBack);
  };

  const handleFlashcardNext = (rating: "again" | "got-it") => {
    // Update interval based on rating (simplified SRS)
    const updatedFlashcards = [...flashcards];
    const currentCard = updatedFlashcards[currentFlashcardIndex];
    
    if (rating === "got-it") {
      currentCard.interval_days = Math.max(1, currentCard.interval_days * 2);
    } else {
      currentCard.interval_days = 0;
    }
    
    setCurrentFlashcardIndex((prev) => (prev + 1) % updatedFlashcards.length);
    setShowFlashcardBack(false);
  };

  const handleQuizAnswer = (answer: string) => {
    if (quizAnswered) return;
    
    setQuizAnswered(true);
    
    if (answer === quizQuestions[quizQuestionIndex].correctAnswer) {
      setQuizScore((prev) => prev + 1);
    }
  };

  const handleQuizNext = () => {
    if (quizQuestionIndex < quizQuestions.length - 1) {
      setQuizQuestionIndex((prev) => prev + 1);
      setQuizAnswered(false);
    } else {
      // Quiz complete
      setMode("quiz-complete");
    }
  };

  const handleModeChange = (newMode: "flashcards" | "quiz" | "quiz-complete") => {
    setMode(newMode);
    setCurrentFlashcardIndex(0);
    setShowFlashcardBack(false);
    setQuizScore(0);
    setQuizQuestionIndex(0);
    setQuizAnswered(false);
  };

  // Render quiz complete screen
  if (mode === "quiz-complete") {
    return (
      <div className="min-h-screen bg-background">
        <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur">
          <div className="mx-auto flex max-w-2xl items-center justify-between px-4 py-3">
            <Button variant="ghost" size="sm" onClick={handleBack}>
              <ArrowLeft className="mr-2 h-4 w-4" />
              Back to Dashboard
            </Button>
            <h1 className="text-lg font-semibold">Quiz Complete</h1>
          </div>
        </header>
        
        <main className="mx-auto max-w-2xl px-4 py-12">
          <Card className="text-center">
            <CardContent className="pt-10">
              <div className="mx-auto mb-6 flex h-20 w-20 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
                <CheckCircle className="h-10 w-10 text-green-600 dark:text-green-400" />
              </div>
              
              <h2 className="text-2xl font-bold">Quiz Complete!</h2>
              <p className="mt-2 text-muted-foreground">
                You scored {quizScore} out of {quizQuestions.length}
              </p>
              
              <div className="mt-8 space-y-3">
                <Button onClick={() => handleModeChange("quiz")}>
                  <RotateCcw className="mr-2 h-4 w-4" />
                  Try Again
                </Button>
                <Button variant="outline" onClick={() => handleModeChange("flashcards")}>
                  Back to Flashcards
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
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <Button variant="ghost" size="sm" onClick={handleBack}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Dashboard
          </Button>
          <div className="flex gap-2 rounded-lg bg-muted p-1">
            <Button
              variant={mode === "flashcards" ? "default" : "ghost"}
              size="sm"
              onClick={() => handleModeChange("flashcards")}
            >
              Flashcards
            </Button>
            <Button
              variant={mode === "quiz" ? "default" : "ghost"}
              size="sm"
              onClick={() => handleModeChange("quiz")}
            >
              Quiz
            </Button>
          </div>
          <div className="w-16" /> {/* Spacer */}
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-6">
        {/* Mode: Flashcards */}
        {mode === "flashcards" && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                Flashcard {currentFlashcardIndex + 1} of {flashcards.length}
              </p>
              {flashcards[currentFlashcardIndex].interval_days > 0 && (
                <Badge variant="secondary">
                  Review in {flashcards[currentFlashcardIndex].interval_days} days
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
                    {flashcards[currentFlashcardIndex].front}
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
                      {flashcards[currentFlashcardIndex].back}
                    </p>
                  </div>
                  
                  <div className="mt-4 flex items-center justify-center gap-4">
                    <span className="text-xs text-muted-foreground">
                      Source: p. {flashcards[currentFlashcardIndex].page_pdf}
                    </span>
                  </div>

                  <div className="mt-6 flex justify-center gap-3">
                    <Button variant="destructive" onClick={() => handleFlashcardNext("again")}>
                      <XCircle className="mr-2 h-4 w-4" />
                      Again
                    </Button>
                    <Button variant="default" onClick={() => handleFlashcardNext("got-it")}>
                      <CheckCircle className="mr-2 h-4 w-4" />
                      Got It
                    </Button>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        )}

        {/* Mode: Quiz */}
        {mode === "quiz" && (
          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                Question {quizQuestionIndex + 1} of {quizQuestions.length}
              </p>
              <Badge variant="secondary">Score: {quizScore}</Badge>
            </div>

            <Card className="min-h-[250px]">
              <CardContent className="pt-8">
                <div className="mb-6">
                  <span className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                    Question
                  </span>
                </div>
                
                <div className="min-h-[60px] flex items-center justify-center">
                  <p className="text-lg font-medium leading-relaxed">
                    {quizQuestions[quizQuestionIndex].question}
                  </p>
                </div>

                {quizAnswered ? (
                  <div className="mt-8 space-y-3">
                    <div className="text-center text-sm">
                      {quizQuestions[quizQuestionIndex].options.find(
                        opt => opt === quizQuestions[quizQuestionIndex].correctAnswer
                      ) && (
                        <span className="text-green-600 dark:text-green-400">
                          Correct! The answer is {quizQuestions[quizQuestionIndex].correctAnswer}
                        </span>
                      )}
                    </div>
                    
                    <div className="mt-6 flex justify-center">
                      <Button onClick={handleQuizNext}>
                        {quizQuestionIndex < quizQuestions.length - 1 ? "Next Question" : "See Results"}
                      </Button>
                    </div>
                  </div>
                ) : (
                  <div className="mt-8 grid gap-3">
                    {quizQuestions[quizQuestionIndex].options.map((option, i) => (
                      <Button
                        key={i}
                        variant="outline"
                        onClick={() => handleQuizAnswer(option)}
                        className="justify-start text-left"
                      >
                        {option}
                      </Button>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            {quizAnswered && quizQuestionIndex < quizQuestions.length - 1 && (
              <div className="text-center">
                <Button variant="outline" onClick={handleQuizNext}>
                  Next Question
                </Button>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}