"use client";

import { Button } from "@/components/ui/button";
import { Toggle } from "@/components/ui/toggle";

interface HighYieldToggleProps {
  enabled: boolean;
  onChange: (enabled: boolean) => void;
  className?: string;
}

export function HighYieldToggle({ enabled, onChange, className }: HighYieldToggleProps) {
  return (
    <Toggle
      pressed={enabled}
      onPressedChange={onChange}
      className={className}
      aria-label="Toggle high-yield items only"
    >
      {enabled ? "High-yield only" : "All items"}
    </Toggle>
  );
}