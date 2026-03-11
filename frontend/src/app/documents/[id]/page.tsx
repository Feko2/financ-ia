"use client";

import { useParams, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ExternalLink, Search, X } from "lucide-react";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import {
  type AnnotationType,
  buildSegments,
  getTypeConfig,
} from "@/lib/highlighter";
import AnnotationPanel from "@/components/document/annotation-panel";

const ALL_TYPES = new Set<AnnotationType>([
  "sentiment",
  "entity",
  "risk",
  "obligation",
]);

export default function DocumentDetailPage() {
  const { id } = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const docId = Number(id);

  const textPanelRef = useRef<HTMLDivElement>(null);
  const hasDeepLinked = useRef(false);

  const [activeTypes, setActiveTypes] = useState<Set<AnnotationType>>(
    new Set(ALL_TYPES)
  );
  const [pulsingId, setPulsingId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);

  const { data: doc, isLoading: docLoading } = useQuery({
    queryKey: ["document", docId],
    queryFn: () => api.documents.get(docId),
    enabled: !isNaN(docId),
  });

  const { data: annotations, isLoading: annLoading } = useQuery({
    queryKey: ["document-annotations", docId],
    queryFn: () => api.documents.annotations(docId),
    enabled: !isNaN(docId),
  });

  // URL-param deep-linking: ?type=risk&annotationId=5
  useEffect(() => {
    if (hasDeepLinked.current || !annotations) return;

    const paramType = searchParams.get("type") as AnnotationType | null;
    const paramAnnotationId = searchParams.get("annotationId");

    if (paramType && paramAnnotationId) {
      hasDeepLinked.current = true;
      setTimeout(() => {
        scrollToHighlight(paramType, Number(paramAnnotationId));
      }, 500);
    }
  }, [annotations, searchParams]);

  const toggleType = useCallback((type: AnnotationType) => {
    setActiveTypes((prev) => {
      const next = new Set(prev);
      if (next.has(type)) next.delete(type);
      else next.add(type);
      return next;
    });
  }, []);

  const scrollToHighlight = useCallback(
    (type: AnnotationType, annotationId: number) => {
      const el = textPanelRef.current?.querySelector(
        `[data-ann-type="${type}"][data-ann-id="${annotationId}"]`
      );
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "center" });
        const key = `${type}-${annotationId}`;
        setPulsingId(key);
        setTimeout(() => setPulsingId(null), 2000);
      }
    },
    []
  );

  const scrollToCard = useCallback(
    (type: AnnotationType, annotationId: number) => {
      const card = document.getElementById(
        `ann-card-${type}-${annotationId}`
      );
      if (card) {
        card.scrollIntoView({ behavior: "smooth", block: "center" });
        card.classList.add("ring-2", "ring-ring");
        setTimeout(() => card.classList.remove("ring-2", "ring-ring"), 1500);
      }
    },
    []
  );

  if (docLoading || annLoading) {
    return (
      <div className="flex items-center justify-center py-24">
        <div className="h-6 w-6 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    );
  }

  if (!doc) {
    return (
      <div className="py-24 text-center">
        <h2 className="text-lg font-semibold font-headline">
          Document not found
        </h2>
        <Link
          href="/documents"
          className="mt-2 inline-block text-sm text-primary underline"
        >
          Back to Documents
        </Link>
      </div>
    );
  }

  const segments =
    annotations && doc.raw_text
      ? buildSegments(doc.raw_text, annotations, activeTypes)
      : [];

  return (
    <div className="space-y-3">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <Link
            href="/documents"
            className="mb-1.5 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground transition-colors"
          >
            <ArrowLeft className="h-3 w-3" />
            Documents
          </Link>
          <h1 className="text-xl font-bold tracking-tight font-headline">
            {doc.title}
          </h1>
          {doc.summary && (
            <p className="mt-1 text-xs text-muted-foreground leading-relaxed max-w-3xl">
              {doc.summary}
            </p>
          )}
        </div>
        <div className="flex shrink-0 items-center gap-2">
          <Badge variant="outline" className="text-[10px]">
            {doc.source}
          </Badge>
          <Badge variant="secondary" className="text-[10px]">
            {doc.module}
          </Badge>
          {doc.url && (
            <a
              href={doc.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1 rounded border border-border px-2 py-1 text-[10px] font-medium text-primary hover:bg-primary/10 transition-colors"
            >
              <ExternalLink className="h-3 w-3" />
              View Original
            </a>
          )}
        </div>
      </div>

      {/* Annotation stats bar */}
      {annotations && (
        <div className="flex items-center gap-px overflow-x-auto rounded border border-border bg-border">
          {(
            ["sentiment", "entity", "risk", "obligation"] as AnnotationType[]
          ).map((t) => {
            const cfg = getTypeConfig(t);
            const count =
              t === "sentiment"
                ? annotations.sentiments.length
                : t === "entity"
                  ? annotations.entities.length
                  : t === "risk"
                    ? annotations.risk_signals.length
                    : annotations.obligations.length;
            return (
              <div
                key={t}
                className="flex flex-1 min-w-[100px] items-center gap-2 bg-card px-3 py-1.5"
              >
                <span
                  className={cn(
                    "h-2.5 w-2.5 rounded-sm shrink-0",
                    cfg.bg,
                    cfg.border
                  )}
                />
                <span className="text-[10px] text-muted-foreground">
                  {cfg.label}
                </span>
                <span className="text-xs font-bold font-data ml-auto">
                  {count}
                </span>
              </div>
            );
          })}
        </div>
      )}

      {/* Split panel */}
      <div
        className="grid grid-cols-1 lg:grid-cols-3 gap-3"
        style={{ minHeight: "70vh" }}
      >
        {/* Text panel */}
        <div className="lg:col-span-2 flex flex-col rounded border border-border bg-card overflow-hidden">
          {/* Search bar */}
          <div className="flex items-center gap-2 border-b border-border px-3 py-1.5">
            <button
              onClick={() => setSearchOpen(!searchOpen)}
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              <Search className="h-3.5 w-3.5" />
            </button>
            {searchOpen && (
              <div className="flex flex-1 items-center gap-2">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search within document..."
                  className="flex-1 bg-transparent text-xs outline-none placeholder:text-muted-foreground/50"
                  autoFocus
                />
                {searchQuery && (
                  <button
                    onClick={() => {
                      setSearchQuery("");
                      setSearchOpen(false);
                    }}
                    className="text-muted-foreground hover:text-foreground"
                  >
                    <X className="h-3 w-3" />
                  </button>
                )}
              </div>
            )}
            {!searchOpen && (
              <span className="text-[10px] text-muted-foreground">
                Click to search within document
              </span>
            )}
          </div>

          {/* Text content */}
          <div
            ref={textPanelRef}
            className="flex-1 overflow-y-auto p-4 text-sm leading-relaxed whitespace-pre-wrap font-sans"
            style={{ maxHeight: "72vh" }}
          >
            {segments.length > 0 ? (
              segments.map((seg, i) => {
                const text = highlightSearch(seg.text, searchQuery);

                if (seg.highlights.length === 0) {
                  return <span key={i}>{text}</span>;
                }

                const primaryHighlight = seg.highlights[0];
                const cfg = getTypeConfig(primaryHighlight.type);
                const key = `${primaryHighlight.type}-${primaryHighlight.annotationId}`;
                const isPulsing = pulsingId === key;

                return (
                  <mark
                    key={i}
                    data-ann-type={primaryHighlight.type}
                    data-ann-id={primaryHighlight.annotationId}
                    className={cn(
                      "cursor-pointer rounded-sm px-0.5 transition-all text-foreground",
                      cfg.bg,
                      cfg.border,
                      isPulsing && "animate-pulse ring-2 ring-primary"
                    )}
                    onClick={() =>
                      scrollToCard(
                        primaryHighlight.type,
                        primaryHighlight.annotationId
                      )
                    }
                    title={`${cfg.label} — click to see annotation`}
                  >
                    {text}
                  </mark>
                );
              })
            ) : (
              <span className="text-muted-foreground">
                {doc.raw_text || "No text content available."}
              </span>
            )}
          </div>
        </div>

        {/* Annotation sidebar */}
        <div
          className="overflow-hidden rounded border border-border bg-card"
          style={{ maxHeight: "75vh" }}
        >
          {annotations ? (
            <AnnotationPanel
              annotations={annotations}
              activeTypes={activeTypes}
              onToggleType={toggleType}
              onCardClick={scrollToHighlight}
              documentId={docId}
            />
          ) : (
            <div className="flex items-center justify-center h-full">
              <p className="text-xs text-muted-foreground">
                No annotations available.
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Legend */}
      <div className="flex flex-wrap gap-4 text-[10px] text-muted-foreground">
        {(
          ["sentiment", "entity", "risk", "obligation"] as AnnotationType[]
        ).map((t) => {
          const cfg = getTypeConfig(t);
          return (
            <span key={t} className="flex items-center gap-1">
              <span
                className={cn(
                  "inline-block h-2.5 w-2.5 rounded-sm",
                  cfg.bg,
                  cfg.border
                )}
              />
              {cfg.label}
            </span>
          );
        })}
      </div>
    </div>
  );
}

function highlightSearch(
  text: string,
  query: string
): React.ReactNode {
  if (!query || query.length < 2) return text;

  const lowerText = text.toLowerCase();
  const lowerQuery = query.toLowerCase();
  const parts: React.ReactNode[] = [];
  let lastIndex = 0;

  let pos = lowerText.indexOf(lowerQuery);
  while (pos !== -1) {
    if (pos > lastIndex) {
      parts.push(text.slice(lastIndex, pos));
    }
    parts.push(
      <span
        key={pos}
        className="bg-primary/30 text-foreground rounded-sm px-0.5"
      >
        {text.slice(pos, pos + query.length)}
      </span>
    );
    lastIndex = pos + query.length;
    pos = lowerText.indexOf(lowerQuery, lastIndex);
  }

  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }

  return parts.length > 0 ? <>{parts}</> : text;
}
