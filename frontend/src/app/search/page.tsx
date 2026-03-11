"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { Search, MessageSquare, FileText } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api, type SearchResult, type RAGResponse } from "@/lib/api";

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
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Search & Ask</h1>
        <p className="mt-1 text-muted-foreground">
          Semantic search across all documents or ask questions with AI-powered answers.
        </p>
      </div>

      <Card>
        <CardContent className="pt-6">
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setMode("search")}
                className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm transition-colors ${
                  mode === "search"
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted text-muted-foreground hover:bg-muted/80"
                }`}
              >
                <Search className="h-4 w-4" /> Search
              </button>
              <button
                type="button"
                onClick={() => setMode("ask")}
                className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm transition-colors ${
                  mode === "ask"
                    ? "bg-primary text-primary-foreground"
                    : "bg-muted text-muted-foreground hover:bg-muted/80"
                }`}
              >
                <MessageSquare className="h-4 w-4" /> Ask AI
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
                className="flex-1 rounded-lg border border-input bg-background px-4 py-3 text-sm outline-none ring-ring focus:ring-2"
              />
              <button
                type="submit"
                disabled={isLoading || !query.trim()}
                className="rounded-lg bg-primary px-6 py-3 text-sm font-medium text-primary-foreground hover:bg-primary/90 disabled:opacity-50"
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
            <div className="rounded-lg bg-muted/50 p-4">
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{askMutation.data.answer}</p>
            </div>
            {askMutation.data.sources.length > 0 && (
              <div>
                <h4 className="mb-2 text-sm font-semibold text-muted-foreground">Sources</h4>
                <div className="space-y-2">
                  {askMutation.data.sources.map((src, i) => (
                    <SourceCard key={i} result={src} />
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
            <CardDescription>{searchMutation.data.total} matches found</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {searchMutation.data.results.map((result, i) => (
                <SourceCard key={i} result={result} />
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function SourceCard({ result }: { result: SearchResult }) {
  return (
    <div className="rounded-lg border border-border p-3 hover:bg-muted/30 transition-colors">
      <div className="flex items-center gap-2 mb-1">
        <FileText className="h-3.5 w-3.5 text-muted-foreground" />
        <span className="text-sm font-medium">{result.document_title}</span>
        <Badge variant="outline" className="text-[10px]">{result.source}</Badge>
        <Badge variant="secondary" className="text-[10px]">{result.module}</Badge>
        <span className="ml-auto text-[10px] text-muted-foreground">
          {(result.similarity * 100).toFixed(0)}% match
        </span>
      </div>
      <p className="text-xs text-muted-foreground leading-relaxed line-clamp-3">{result.chunk_text}</p>
    </div>
  );
}
