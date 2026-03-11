"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import Link from "next/link";
import { Search, MessageSquare, FileText, ExternalLink } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api, type SearchResult } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<"search" | "ask">("search");

  const searchMutation = useMutation({
    mutationFn: (q: string) => api.search.semantic(q),
  });

  const askMutation = useMutation({
    mutationFn: (q: string) => api.search.ask(q),
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    if (mode === "search") {
      searchMutation.mutate(query);
    } else {
      askMutation.mutate(query);
    }
  };

  const isLoading = searchMutation.isPending || askMutation.isPending;

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Search & Ask
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Semantic search across all documents or ask questions with AI-powered
          answers.
        </p>
      </div>

      <Card>
        <CardContent className="p-4">
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="flex gap-1">
              <button
                type="button"
                onClick={() => setMode("search")}
                className={cn(
                  "flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-colors",
                  mode === "search"
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted text-muted-foreground hover:bg-muted/80"
                )}
              >
                <Search className="h-3 w-3" /> Search
              </button>
              <button
                type="button"
                onClick={() => setMode("ask")}
                className={cn(
                  "flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-colors",
                  mode === "ask"
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted text-muted-foreground hover:bg-muted/80"
                )}
              >
                <MessageSquare className="h-3 w-3" /> Ask AI
              </button>
            </div>

            <div className="flex gap-2">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={
                  mode === "search"
                    ? "Search for topics, entities, risk signals..."
                    : "Ask a question about Mexican financial regulations..."
                }
                className="flex-1 rounded border border-input bg-background px-3 py-2 text-sm outline-none ring-ring focus:ring-1"
              />
              <button
                type="submit"
                disabled={isLoading || !query.trim()}
                className="rounded bg-primary px-4 py-2 text-xs font-semibold text-primary-foreground hover:bg-primary/90 disabled:opacity-50 transition-colors"
              >
                {isLoading ? "..." : mode === "search" ? "Search" : "Ask"}
              </button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Ask results */}
      {askMutation.data && mode === "ask" && (
        <Card>
          <CardHeader>
            <CardTitle>Answer</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded border border-border bg-muted/30 p-4">
              <p className="text-sm leading-relaxed whitespace-pre-wrap">
                {askMutation.data.answer}
              </p>
            </div>
            {askMutation.data.sources.length > 0 && (
              <div>
                <h4 className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                  Sources
                </h4>
                <div className="divide-y divide-border rounded border border-border overflow-hidden">
                  {askMutation.data.sources.map((src, i) => (
                    <SourceCard key={i} result={src} query={query} />
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Search results */}
      {searchMutation.data && mode === "search" && (
        <Card>
          <CardHeader>
            <CardTitle>Results</CardTitle>
            <span className="text-[10px] font-data text-muted-foreground">
              {searchMutation.data.total} matches
            </span>
          </CardHeader>
          <CardContent className="p-0">
            <div className="divide-y divide-border">
              {searchMutation.data.results.map((result, i) => (
                <SourceCard key={i} result={result} query={query} />
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function SourceCard({
  result,
  query,
}: {
  result: SearchResult;
  query: string;
}) {
  return (
    <div className="px-4 py-3 hover:bg-muted/30 transition-colors">
      <div className="flex items-center gap-2 mb-1">
        <FileText className="h-3 w-3 text-muted-foreground shrink-0" />
        <Link
          href={`/documents/${result.document_id}`}
          className="text-xs font-medium text-foreground hover:text-primary hover:underline inline-flex items-center gap-1"
        >
          {result.document_title}
          <ExternalLink className="h-2.5 w-2.5 text-muted-foreground" />
        </Link>
        <Badge variant="outline" className="text-[10px] px-1.5 py-0">
          {result.source}
        </Badge>
        <Badge variant="secondary" className="text-[10px] px-1.5 py-0">
          {result.module}
        </Badge>
        <span className="ml-auto text-[10px] font-data text-muted-foreground">
          {(result.similarity * 100).toFixed(0)}%
        </span>
      </div>
      {/* Show chunk text with query terms highlighted */}
      <p className="text-[11px] text-muted-foreground leading-relaxed line-clamp-3 border-l-2 border-primary/30 pl-2 mt-1">
        {highlightTerms(result.chunk_text, query)}
      </p>
    </div>
  );
}

function highlightTerms(text: string, query: string): React.ReactNode {
  if (!query || query.length < 2) return text;

  const terms = query
    .toLowerCase()
    .split(/\s+/)
    .filter((t) => t.length > 2);
  if (terms.length === 0) return text;

  const pattern = new RegExp(`(${terms.map(escapeRegex).join("|")})`, "gi");
  const parts = text.split(pattern);

  return (
    <>
      {parts.map((part, i) =>
        terms.some((t) => part.toLowerCase() === t) ? (
          <span key={i} className="bg-primary/20 text-foreground rounded-sm px-0.5 font-medium">
            {part}
          </span>
        ) : (
          part
        )
      )}
    </>
  );
}

function escapeRegex(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}
