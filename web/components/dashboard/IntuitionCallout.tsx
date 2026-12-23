"use client";

import { Card } from "@/components/ui/card";

interface IntuitionProps {
  title: string;
  story: string;
}

export function IntuitionCallout({ title, story }: IntuitionProps) {
  return (
    <Card className="border-2 border-amber-200 bg-amber-50 p-4 dark:border-amber-900/50 dark:bg-amber-950/20">
      <div className="mb-3 flex items-center gap-2">
        <div className="rounded-md bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-800 dark:bg-amber-900 dark:text-amber-200">
          Do Not Quote in Exam
        </div>
        <span className="text-xs text-muted-foreground">{title}</span>
      </div>
      <p className="text-sm leading-relaxed text-amber-950/80 dark:text-amber-100/80">
        {story}
      </p>
    </Card>
  );
}