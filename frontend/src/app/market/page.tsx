"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { SentimentChart } from "@/components/charts/sentiment-chart";
import { SectorHeatmap } from "@/components/charts/sector-heatmap";
import { api } from "@/lib/api";

export default function MarketSentimentPage() {
  const { data: overview } = useQuery({ queryKey: ["market-overview"], queryFn: api.market.overview });
  const { data: sentiments } = useQuery({ queryKey: ["sentiment-list"], queryFn: () => api.market.sentiment() });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Market Sentiment</h1>
        <p className="mt-1 text-muted-foreground">
          Sentiment analysis from Banxico publications, BMV filings, and financial news.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Sentiment Over Time</CardTitle>
            <CardDescription>Aggregated daily sentiment score (-1 to +1)</CardDescription>
          </CardHeader>
          <CardContent>
            <SentimentChart data={overview?.sentiment_timeline ?? []} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Sector Heatmap</CardTitle>
            <CardDescription>Average sentiment per sector</CardDescription>
          </CardHeader>
          <CardContent>
            <SectorHeatmap data={overview?.sector_heatmap ?? []} />
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Recent Sentiment Scores</CardTitle>
          <CardDescription>Per-document sentiment analysis results</CardDescription>
        </CardHeader>
        <CardContent>
          {sentiments && sentiments.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-left text-muted-foreground">
                    <th className="pb-3 pr-4 font-medium">Document</th>
                    <th className="pb-3 pr-4 font-medium">Sector</th>
                    <th className="pb-3 pr-4 font-medium">Score</th>
                    <th className="pb-3 pr-4 font-medium">Confidence</th>
                    <th className="pb-3 font-medium">Date</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {sentiments.map((s) => (
                    <tr key={s.id} className="hover:bg-muted/50">
                      <td className="py-3 pr-4 font-medium">{s.document_title ?? `Doc #${s.document_id}`}</td>
                      <td className="py-3 pr-4">
                        {s.sector ? (
                          <Badge variant="secondary" className="capitalize">
                            {s.sector.replace(/_/g, " ")}
                          </Badge>
                        ) : (
                          "—"
                        )}
                      </td>
                      <td className="py-3 pr-4">
                        <span className={s.score > 0 ? "text-emerald-600 font-semibold" : "text-red-600 font-semibold"}>
                          {s.score.toFixed(3)}
                        </span>
                      </td>
                      <td className="py-3 pr-4 text-muted-foreground">{(s.confidence * 100).toFixed(0)}%</td>
                      <td className="py-3 text-muted-foreground">
                        {new Date(s.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No sentiment data yet. Ingest documents to begin analysis.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
