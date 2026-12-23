"use client";

import { Badge } from "@/components/ui/badge";

interface PageChipProps {
  page: number;
  onOpenSource?: (page: number) => void;
  variant?: "default" | "secondary";
  warningText?: string;
}

export function PageChip({ 
  page, 
  onOpenSource, 
  variant = "default", 
  warningText 
}: PageChipProps) {
  const handleClick = () => {
    if (onOpenSource) {
      onOpenSource(page);
    }
  };

  const baseClasses = "cursor-pointer hover:opacity-80 transition-opacity";
  const variantClasses = {
    default: "bg-primary text-primary-foreground hover:bg-primary/90",
    secondary: "bg-secondary text-secondary-foreground hover:bg-secondary/80",
  };

  return (
    <Badge
      variant="default"
      onClick={handleClick}
      className={`inline-flex items-center ${baseClasses} ${variantClasses[variant]}`}
    >
      <span className="font-mono text-xs">p.</span>
      <span className="ml-0.5">{page}</span>
    </Badge>
  );
}