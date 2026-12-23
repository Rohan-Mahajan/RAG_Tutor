"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { MessageSquare, ArrowLeft, Bot, User, AlertCircle } from "lucide-react";

interface AnswerBullets {
  text: string;
  page_pdf: number;
  quote: string;
}

interface QAResponse {
  bullets: AnswerBullets[];
  not_found: boolean;
}

export default function AskPage({ params }: { params: { id: string } }) {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState<QAResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const suggestedQuestions = [
    "What are the contraindications of this medication?",
    "What is the normal range for this lab value?",
    "When should this drug be administered?",
    "What are the common side effects?",
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setError(null);
    setAnswer(null);

    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          document_id: params.id,
          question: question,
        }),
      });

      if (!response.ok) {
        throw new Error("Failed to get answer");
      }

      const data = await response.json();
      setAnswer(data);
    } catch (err) {
      console.error("Error asking question:", err);
      setError(err instanceof Error ? err.message : "Failed to get answer");
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestedClick = (q: string) => {
    setQuestion(q);
  };

  const handleBack = () => {
    router.push(`/d/${params.id}`);
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="mx-auto flex max-w-3xl items-center justify-between px-4 py-3">
          <Button variant="ghost" size="sm" onClick={handleBack}>
            <ArrowLeft className="mr-2 h-4 w-4" />
            Back to Dashboard
          </Button>
          <h1 className="text-lg font-semibold">Ask Questions</h1>
          <div className="w-16" /> {/* Spacer */}
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-4 py-6">
        {/* Suggested Questions */}
        <div className="mb-8 space-y-3">
          <h2 className="text-sm font-medium text-muted-foreground">Try asking:</h2>
          <div className="flex flex-wrap gap-2">
            {suggestedQuestions.map((q, i) => (
              <Button
                key={i}
                variant="outline"
                size="sm"
                onClick={() => handleSuggestedClick(q)}
              >
                {q}
              </Button>
            ))}
          </div>
        </div>

        {/* Question Input */}
        <Card className="mb-8">
          <CardHeader className="pb-2">
            <CardTitle className="text-base">Ask a question</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div className="flex gap-2">
                <Input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Type your question here..."
                  className="flex-1"
                  disabled={loading}
                />
                <Button type="submit" disabled={loading || !question.trim()}>
                  {loading ? "Thinking..." : "Ask"}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                Questions are answered only from the uploaded PDF. If not found, we'll say so.
              </p>
            </form>
          </CardContent>
        </Card>

        {/* Answer Display */}
        {error && (
          <Card className="mb-6 border-red-200 bg-red-50 dark:border-red-900/50 dark:bg-red-950/20">
            <CardContent className="pt-4">
              <div className="flex items-start gap-3">
                <AlertCircle className="mt-0.5 h-5 w-5 text-red-500" />
                <div>
                  <p className="font-medium text-red-700 dark:text-red-300">Error</p>
                  <p className="text-sm text-red-600 dark:text-red-400">{error}</p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {answer && answer.not_found && (
          <Card className="mb-6 border-amber-200 bg-amber-50 dark:border-amber-900/50 dark:bg-amber-950/20">
            <CardContent className="pt-4">
              <div className="flex items-start gap-3">
                <AlertCircle className="mt-0.5 h-5 w-5 text-amber-500" />
                <div>
                  <p className="font-medium text-amber-700 dark:text-amber-300">
                    Not found in this PDF
                  </p>
                  <p className="text-sm text-amber-600 dark:text-amber-400">
                    I couldn't find information about this in the document. Try asking about something else.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {answer && !answer.not_found && answer.bullets.length > 0 && (
          <div className="space-y-6">
            <h2 className="text-lg font-semibold">Answer</h2>
            
            {answer.bullets.map((bullet, i) => (
              <Card key={i}>
                <CardContent className="pt-4">
                  <div className="flex gap-3">
                    <Bot className="mt-0.5 h-5 w-5 text-primary" />
                    <div className="flex-1">
                      <p className="text-sm leading-relaxed">{bullet.text}</p>
                      <div className="mt-3 flex items-center gap-2 text-xs">
                        <span className="text-muted-foreground">Source: p. {bullet.page_pdf}</span>
                        <span className="text-muted-foreground">•</span>
                        <span className="text-xs italic text-muted-foreground/80">
                          "{bullet.quote}"
                        </span>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {!answer && !error && (
          <div className="text-center text-muted-foreground">
            <p className="py-8">Ask a question to get started</p>
          </div>
        )}
      </main>
    </div>
  );
}