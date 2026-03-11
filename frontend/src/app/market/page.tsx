"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { SentimentChart } from "@/components/charts/sentiment-chart";
import { SectorHeatmap } from "@/components/charts/sector-heatmap";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function MarketSentimentPage() {
  const { data: overview } = useQuery({
    queryKey: ["market-overview"],
    queryFn: api.market.overview,
  });
  const { data: sentiments } = useQuery({
    queryKey: ["sentiment-list"],
    queryFn: () => api.market.sentiment(),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Market Sentiment
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Sentiment analysis from Banxico publications, BMV filings, and
          financial news.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Sentiment Over Time</CardTitle>
          </CardHeader>
          <CardContent>
            <SentimentChart data={overview?.sentiment_timeline ?? []} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Sector Heatmap</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <SectorHeatmap data={overview?.sector_heatmap ?? []} />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Sentiment Scores</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {sentiments && sentiments.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-left">
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Document
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Sector
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Score
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Confidence
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Date
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {sentiments.map((s) => (
                    <tr
                      key={s.id}
                      className="hover:bg-muted/30 transition-colors"
                    >
                      <td className="px-4 py-2.5">
                        <Link
                          href={`/documents/${s.document_id}`}
                          className="font-medium text-foreground hover:text-primary hover:underline inline-flex items-center gap-1"
                        >
                          {s.document_title ?? `Doc #${s.document_id}`}
                          <ExternalLink className="h-2.5 w-2.5 text-muted-foreground" />
                        </Link>
                      </td>
                      <td className="px-4 py-2.5">
                        {s.sector ? (
                          <Badge
                            variant="secondary"
                            className="capitalize text-[10px] px-1.5 py-0"
                          >
                            {s.sector.replace(/_/g, " ")}
                          </Badge>
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </td>
                      <td className="px-4 py-2.5">
                        <span
                          className={cn(
                            "font-bold font-data",
                            s.score > 0
                              ? "text-positive"
                              : s.score < 0
                                ? "text-negative"
                                : "text-muted-foreground"
                          )}
                        >
                          {s.score >= 0 ? "+" : ""}
                          {s.score.toFixed(3)}
                        </span>
                      </td>
                      <td className="px-4 py-2.5 text-muted-foreground font-data">
                        {(s.confidence * 100).toFixed(0)}%
                      </td>
                      <td className="px-4 py-2.5 text-muted-foreground font-data">
                        {new Date(s.created_at).toLocaleDateString("en-US", {
                          month: "short",
                          day: "numeric",
                        })}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="px-4 py-8 text-center text-xs text-muted-foreground">
              No sentiment data yet. Ingest documents to begin analysis.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
