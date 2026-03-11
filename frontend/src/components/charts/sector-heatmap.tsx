"use client";

import { cn } from "@/lib/utils";
import type { SectorHeatmapEntry } from "@/lib/api";

interface Props {
  data: SectorHeatmapEntry[];
}

function sentimentColor(score: number): string {
  if (score > 0.3) return "bg-emerald-500/80 text-white";
  if (score > 0.1) return "bg-emerald-400/60 text-emerald-950";
  if (score > -0.1) return "bg-gray-300/60 text-gray-800 dark:bg-gray-600/40 dark:text-gray-200";
  if (score > -0.3) return "bg-amber-400/60 text-amber-950";
  return "bg-red-500/80 text-white";
}

export function SectorHeatmap({ data }: Props) {
  if (data.length === 0) {
    return (
      <div className="flex h-48 items-center justify-center text-sm text-muted-foreground">
        No sector data available yet.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
      {data.map((sector) => (
        <div
          key={sector.sector}
          className={cn(
            "flex flex-col items-center justify-center rounded-lg p-4 transition-transform hover:scale-105",
            sentimentColor(sector.avg_sentiment)
          )}
        >
          <span className="text-sm font-semibold capitalize">{sector.sector.replace(/_/g, " ")}</span>
          <span className="mt-1 text-2xl font-bold">{sector.avg_sentiment.toFixed(2)}</span>
          <span className="text-xs opacity-75">{sector.doc_count} docs</span>
        </div>
      ))}
    </div>
  );
}
