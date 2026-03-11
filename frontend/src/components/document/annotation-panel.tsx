"use client";

import { useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { cn } from "@/lib/utils";
import { type AnnotationType, getTypeConfig } from "@/lib/highlighter";
import type { DocumentAnnotations } from "@/lib/api";

const ALL_TYPES: AnnotationType[] = [
  "sentiment",
  "entity",
  "risk",
  "obligation",
];

interface AnnotationPanelProps {
  annotations: DocumentAnnotations;
  activeTypes: Set<AnnotationType>;
  onToggleType: (type: AnnotationType) => void;
  onCardClick: (type: AnnotationType, annotationId: number) => void;
  documentId?: number;
}

export default function AnnotationPanel({
  annotations,
  activeTypes,
  onToggleType,
  onCardClick,
  documentId,
}: AnnotationPanelProps) {
  const [expandedType, setExpandedType] = useState<AnnotationType | null>(
    null
  );

  const counts: Record<AnnotationType, number> = {
    sentiment: annotations.sentiments.length,
    entity: annotations.entities.length,
    risk: annotations.risk_signals.length,
    obligation: annotations.obligations.length,
  };

  const total = Object.values(counts).reduce((a, b) => a + b, 0);

  return (
    <div className="flex h-full flex-col">
      {/* Header */}
      <div className="border-b border-border px-4 py-2.5">
        <p className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
          Extracted Intelligence
        </p>
        <p className="text-xs font-data text-foreground mt-0.5">
          {total} annotation{total !== 1 ? "s" : ""} found
        </p>
      </div>

      {/* Type sections */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {ALL_TYPES.map((type) => {
          const cfg = getTypeConfig(type);
          const count = counts[type];
          const active = activeTypes.has(type);
          const expanded = expandedType === type;

          return (
            <TypeSection
              key={type}
              type={type}
              cfg={cfg}
              count={count}
              active={active}
              expanded={expanded}
              onToggleActive={() => onToggleType(type)}
              onToggleExpand={() =>
                setExpandedType(expanded ? null : type)
              }
              annotations={annotations}
              onCardClick={onCardClick}
              documentId={documentId}
            />
          );
        })}
      </div>
    </div>
  );
}

function TypeSection({
  type,
  cfg,
  count,
  active,
  expanded,
  onToggleActive,
  onToggleExpand,
  annotations,
  onCardClick,
  documentId,
}: {
  type: AnnotationType;
  cfg: { bg: string; border: string; label: string };
  count: number;
  active: boolean;
  expanded: boolean;
  onToggleActive: () => void;
  onToggleExpand: () => void;
  annotations: DocumentAnnotations;
  onCardClick: (type: AnnotationType, annotationId: number) => void;
  documentId?: number;
}) {
  const items = getItemsForType(type, annotations);

  return (
    <div className="rounded border border-border overflow-hidden">
      {/* Summary row */}
      <div className="flex items-center gap-2 px-3 py-2 bg-card">
        <button
          onClick={onToggleActive}
          className={cn(
            "h-3 w-3 shrink-0 rounded-sm border-2 transition-all",
            active
              ? `${cfg.bg} ${cfg.border}`
              : "border-muted-foreground/30 opacity-40"
          )}
          title={
            active
              ? `Hide ${cfg.label} highlights`
              : `Show ${cfg.label} highlights`
          }
        />

        <button
          onClick={onToggleExpand}
          disabled={count === 0}
          className="flex flex-1 items-center justify-between gap-2 min-w-0 disabled:opacity-40"
        >
          <span className="text-xs font-medium truncate">{cfg.label}</span>
          <span className="flex items-center gap-1.5">
            <span
              className={cn(
                "rounded px-1.5 py-0.5 text-[10px] font-bold font-data",
                count > 0
                  ? `${cfg.bg} text-foreground`
                  : "bg-muted text-muted-foreground"
              )}
            >
              {count}
            </span>
            {count > 0 && (
              <svg
                className={cn(
                  "h-3 w-3 text-muted-foreground transition-transform",
                  expanded && "rotate-180"
                )}
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M19 9l-7 7-7-7"
                />
              </svg>
            )}
          </span>
        </button>
      </div>

      {/* Expanded items */}
      {expanded && count > 0 && (
        <div className="border-t border-border bg-muted/20 divide-y divide-border">
          {items.map((item) => (
            <button
              key={item.id}
              id={`ann-card-${type}-${item.id}`}
              onClick={() => onCardClick(type, item.id)}
              className="w-full text-left px-3 py-2.5 hover:bg-muted/40 transition-colors focus:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold truncate">
                  {item.title}
                </span>
                {item.badge && (
                  <span className="shrink-0 text-[10px] text-muted-foreground font-data">
                    {item.badge}
                  </span>
                )}
              </div>
              <p className="mt-0.5 text-[11px] text-muted-foreground leading-snug line-clamp-2">
                {item.detail}
              </p>
              {/* Deep link for sharing */}
              {documentId && (
                <Link
                  href={`/documents/${documentId}?type=${type}&annotationId=${item.id}`}
                  onClick={(e) => e.stopPropagation()}
                  className="mt-1 inline-flex items-center gap-0.5 text-[9px] text-primary/60 hover:text-primary"
                >
                  <ExternalLink className="h-2 w-2" />
                  permalink
                </Link>
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

interface CompactItem {
  id: number;
  title: string;
  detail: string;
  badge?: string;
}

function getItemsForType(
  type: AnnotationType,
  annotations: DocumentAnnotations
): CompactItem[] {
  switch (type) {
    case "sentiment":
      return annotations.sentiments.map((s) => ({
        id: s.id,
        title: `Score: ${s.score >= 0 ? "+" : ""}${s.score.toFixed(2)}`,
        detail: s.key_phrases.join(", ") || "No key phrases",
        badge: s.sector ?? undefined,
      }));
    case "entity":
      return annotations.entities.map((e) => ({
        id: e.id,
        title: e.entity_name,
        detail:
          e.context_snippet.length > 120
            ? e.context_snippet.slice(0, 120) + "..."
            : e.context_snippet,
        badge: e.entity_type,
      }));
    case "risk":
      return annotations.risk_signals.map((r) => ({
        id: r.id,
        title: `${r.category} — ${r.severity}`,
        detail: r.text.length > 120 ? r.text.slice(0, 120) + "..." : r.text,
      }));
    case "obligation":
      return annotations.obligations.map((o) => ({
        id: o.id,
        title: o.obligation_type,
        detail: o.text.length > 120 ? o.text.slice(0, 120) + "..." : o.text,
        badge: o.deadline ?? undefined,
      }));
  }
}
