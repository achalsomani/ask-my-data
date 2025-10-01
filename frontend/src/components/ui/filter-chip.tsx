"use client";

import { X } from "lucide-react";

type Props = {
  sql: string;
  onClear: () => void;
};

export function FilterChip({ sql, onClear }: Props) {
  return (
    <div className="inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs bg-card">
      <span className="max-w-[50ch] truncate">{sql}</span>
      <button
        aria-label="Clear filter"
        onClick={onClear}
        className="rounded-full p-1 hover:bg-muted"
      >
        <X className="h-3 w-3" />
      </button>
    </div>
  );
}
