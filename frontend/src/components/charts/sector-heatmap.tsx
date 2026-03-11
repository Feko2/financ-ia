"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ExternalLink, FileText, X } from "lucide-react";
import { cn } from "@/lib/utils";
import { api, type SectorHeatmapEntry } from "@/lib/api";
import { Badge } from "@/components/ui/badge";

interface Props {
  data: SectorHeatmapEntry[];
}

function sentimentColor(score: number): {
  bg: string;
  text: string;
  bar: string;
} {
  if (score > 0.3)
    return {
      bg: "bg-positive/20",
      text: "text-positive",
      bar: "bg-positive",
    };
  if (score > 0.1)
    return {
      bg: "bg-positive/10",
      text: "text-positive",
      bar: "bg-positive/60",
    };
  if (score > -0.1)
    return {
      bg: "bg-muted",
      text: "text-muted-foreground",
      bar: "bg-muted-foreground/30",
    };
  if (score > -0.3)
    return {
      bg: "bg-warning/10",
      text: "text-warning",
      bar: "bg-warning/60",
    };
  return {
    bg: "bg-negative/20",
    text: "text-negative",
    bar: "bg-negative",
  };
}

export function SectorHeatmap({ data }: Props) {
  const [selectedSector, setSelectedSector] = useState<string | null>(null);

  if (data.length === 0) {
    return (
      <div className="flex h-32 items-center justify-center text-xs text-muted-foreground font-data">
        No sector data available yet.
      </div>
    );
  }

  const maxDocs = Math.max(...data.map((d) => d.doc_count), 1);

  return (
    <div className="space-y-0">
      {/* Treemap-style grid weighted by doc_count */}
      <div className="grid grid-cols-3 gap-px bg-border rounded overflow-hidden">
        {data.map((sector) => {
          const colors = sentimentColor(sector.avg_sentiment);
          const selected = selectedSector === sector.sector;
          const weight = Math.max(sector.doc_count / maxDocs, 0.4);

          return (
            <button
              key={sector.sector}
              onClick={() =>
                setSelectedSector(selected ? null : sector.sector)
              }
              className={cn(
                "relative flex flex-col justify-between p-3 text-left transition-all bg-card hover:brightness-110",
                selected && "ring-1 ring-inset ring-primary"
              )}
              style={{ minHeight: `${60 + weight * 40}px` }}
            >
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-medium">
                {sector.sector.replace(/_/g, " ")}
              </span>
              <div className="flex items-end justify-between gap-2 mt-1">
                <span className={cn("text-xl font-bold font-data", colors.text)}>
                  {sector.avg_sentiment >= 0 ? "+" : ""}
                  {sector.avg_sentiment.toFixed(2)}
                </span>
                <span className="text-[10px] text-muted-foreground font-data">
                  {sector.doc_count} doc{sector.doc_count !== 1 ? "s" : ""}
                </span>
              </div>
              {/* Sentiment bar at bottom */}
              <div className="absolute bottom-0 left-0 right-0 h-0.5">
                <div
                  className={cn("h-full", colors.bar)}
                  style={{
                    width: `${Math.min(Math.abs(sector.avg_sentiment) * 100, 100)}%`,
                    marginLeft:
                      sector.avg_sentiment >= 0 ? "50%" : undefined,
                    marginRight:
                      sector.avg_sentiment < 0 ? "50%" : undefined,
                    float: sector.avg_sentiment < 0 ? "right" : undefined,
                  }}
                />
              </div>
            </button>
          );
        })}
      </div>

      {/* Document drill-down panel */}
      {selectedSector && (
        <SectorDocuments
          sector={selectedSector}
          onClose={() => setSelectedSector(null)}
        />
      )}
    </div>
  );
}

function SectorDocuments({
  sector,
  onClose,
}: {
  sector: string;
  onClose: () => void;
}) {
  const { data: sentiments, isLoading } = useQuery({
    queryKey: ["sector-docs", sector],
    queryFn: () => api.market.sentiment({ sector }),
  });

  const uniqueDocs = sentiments
    ? Array.from(
        new Map(
          sentiments.map((s) => [
            s.document_id,
            {
              id: s.document_id,
              title: s.document_title,
              score: s.score,
              confidence: s.confidence,
              key_phrases: s.key_phrases,
              created_at: s.created_at,
            },
          ])
        ).values()
      )
    : [];

  return (
    <div className="mt-px rounded border border-border bg-card animate-in fade-in slide-in-from-top-1 duration-200">
      {/* Panel header */}
      <div className="flex items-center justify-between border-b border-border px-4 py-2">
        <div className="flex items-center gap-2">
          <FileText className="h-3.5 w-3.5 text-muted-foreground" />
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            {sector.replace(/_/g, " ")}
          </span>
          <span className="text-[10px] text-muted-foreground font-data">
            {uniqueDocs.length} document{uniqueDocs.length !== 1 ? "s" : ""}
          </span>
        </div>
        <button
          onClick={onClose}
          className="rounded p-1 text-muted-foreground hover:text-foreground hover:bg-muted/50 transition-colors"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Document list */}
      <div className="max-h-[280px] overflow-y-auto divide-y divide-border">
        {isLoading ? (
          <div className="flex items-center justify-center py-6">
            <div className="h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          </div>
        ) : uniqueDocs.length > 0 ? (
          uniqueDocs.map((doc) => (
            <div
              key={doc.id}
              className="flex items-start gap-3 px-4 py-3 hover:bg-muted/30 transition-colors"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2">
                  <Link
                    href={`/documents/${doc.id}`}
                    className="text-sm font-medium text-foreground hover:text-primary hover:underline truncate"
                  >
                    {doc.title ?? `Document #${doc.id}`}
                  </Link>
                  <Link
                    href={`/documents/${doc.id}`}
                    className="shrink-0 text-muted-foreground hover:text-primary"
                  >
                    <ExternalLink className="h-3 w-3" />
                  </Link>
                </div>

                {/* Key phrases as evidence */}
                {doc.key_phrases &&
                  typeof doc.key_phrases === "object" &&
                  Object.keys(doc.key_phrases).length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {extractPhrases(doc.key_phrases).map((phrase, i) => (
                        <span
                          key={i}
                          className="inline-block rounded bg-primary/10 px-1.5 py-0.5 text-[10px] font-medium text-primary"
                        >
                          {phrase}
                        </span>
                      ))}
                    </div>
                  )}

                {doc.created_at && (
                  <p className="mt-1 text-[10px] text-muted-foreground font-data">
                    {formatRelativeTime(doc.created_at)}
                  </p>
                )}
              </div>

              {/* Sentiment score */}
              <div className="shrink-0 text-right">
                <span
                  className={cn(
                    "text-sm font-bold font-data",
                    doc.score > 0 ? "text-positive" : doc.score < 0 ? "text-negative" : "text-muted-foreground"
                  )}
                >
                  {doc.score >= 0 ? "+" : ""}
                  {doc.score.toFixed(2)}
                </span>
                {doc.confidence != null && (
                  <p className="text-[10px] text-muted-foreground font-data">
                    {(doc.confidence * 100).toFixed(0)}% conf
                  </p>
                )}
              </div>
            </div>
          ))
        ) : (
          <p className="px-4 py-6 text-center text-xs text-muted-foreground">
            No documents found for this sector.
          </p>
        )}
      </div>
    </div>
  );
}

function extractPhrases(keyPhrases: Record<string, unknown>): string[] {
  if (Array.isArray(keyPhrases)) {
    return keyPhrases.filter((p): p is string => typeof p === "string").slice(0, 6);
  }
  if (typeof keyPhrases === "object" && keyPhrases !== null) {
    return Object.keys(keyPhrases).slice(0, 6);
  }
  return [];
}

function formatRelativeTime(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffHours = Math.floor(diffMs / (1000 * 60 * 60));

  if (diffHours < 1) return "Just now";
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}
