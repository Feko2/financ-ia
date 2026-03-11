"use client";

import { useQuery } from "@tanstack/react-query";
import { BarChart3, FileText, Scale, Shield, TrendingUp } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { StatCard } from "@/components/charts/stat-card";
import { SentimentChart } from "@/components/charts/sentiment-chart";
import { SectorHeatmap } from "@/components/charts/sector-heatmap";
import { api } from "@/lib/api";

export default function OverviewPage() {
  const { data: market } = useQuery({ queryKey: ["market-overview"], queryFn: api.market.overview });
  const { data: regulatory } = useQuery({ queryKey: ["reg-overview"], queryFn: api.regulatory.overview });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="mt-1 text-muted-foreground">
          Real-time market and regulatory intelligence for the Mexican financial ecosystem.
        </p>
      </div>

      {/* Stat cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Documents Analyzed"
          value={market?.total_documents ?? 0}
          icon={FileText}
          subtitle="Market module"
        />
        <StatCard
          title="Avg Sentiment"
          value={market?.avg_sentiment?.toFixed(2) ?? "—"}
          icon={TrendingUp}
          trend={
            market?.avg_sentiment
              ? market.avg_sentiment > 0
                ? "up"
                : "down"
              : "neutral"
          }
        />
        <StatCard
          title="Risk Signals"
          value={market?.risk_signal_count ?? 0}
          icon={Shield}
          subtitle="Across all documents"
        />
        <StatCard
          title="Active Obligations"
          value={regulatory?.active_obligations ?? 0}
          icon={Scale}
          subtitle="Regulatory module"
        />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Sentiment Timeline */}
        <Card>
          <CardHeader>
            <CardTitle>Sentiment Timeline</CardTitle>
            <CardDescription>Market sentiment from analyzed documents over time</CardDescription>
          </CardHeader>
          <CardContent>
            <SentimentChart data={market?.sentiment_timeline ?? []} />
          </CardContent>
        </Card>

        {/* Sector Heatmap */}
        <Card>
          <CardHeader>
            <CardTitle>Sector Heatmap</CardTitle>
            <CardDescription>Aggregate sentiment by sector</CardDescription>
          </CardHeader>
          <CardContent>
            <SectorHeatmap data={market?.sector_heatmap ?? []} />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Top Entities */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5" /> Top Entities
            </CardTitle>
          </CardHeader>
          <CardContent>
            {market?.top_entities && market.top_entities.length > 0 ? (
              <div className="space-y-3">
                {market.top_entities.map((entity) => (
                  <div key={entity.entity_id} className="flex items-center justify-between">
                    <div>
                      <span className="font-medium">{entity.name}</span>
                      <Badge variant="secondary" className="ml-2 text-[10px]">
                        {entity.entity_type}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-3 text-sm">
                      <span className="text-muted-foreground">{entity.mention_count} mentions</span>
                      {entity.avg_sentiment !== null && (
                        <span
                          className={
                            entity.avg_sentiment > 0
                              ? "text-emerald-600"
                              : "text-red-600"
                          }
                        >
                          {entity.avg_sentiment.toFixed(2)}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No entity data yet.</p>
            )}
          </CardContent>
        </Card>

        {/* Recent Risk Signals */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-5 w-5" /> Recent Risk Signals
            </CardTitle>
          </CardHeader>
          <CardContent>
            {market?.recent_risk_signals && market.recent_risk_signals.length > 0 ? (
              <div className="space-y-3">
                {market.recent_risk_signals.slice(0, 5).map((signal) => (
                  <div key={signal.id} className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Badge
                        variant={
                          signal.severity === "critical"
                            ? "danger"
                            : signal.severity === "high"
                              ? "warning"
                              : "secondary"
                        }
                      >
                        {signal.severity}
                      </Badge>
                      <Badge variant="outline">{signal.category}</Badge>
                    </div>
                    <p className="text-sm leading-snug">{signal.text.slice(0, 150)}...</p>
                    <p className="text-xs text-muted-foreground">{signal.document_title}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">No risk signals detected yet.</p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Regulatory Summary */}
      {regulatory && (
        <Card>
          <CardHeader>
            <CardTitle>Regulatory Summary</CardTitle>
            <CardDescription>Obligations breakdown by type and affected entity</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid gap-6 sm:grid-cols-2">
              <div>
                <h4 className="mb-3 text-sm font-semibold text-muted-foreground">By Type</h4>
                {Object.keys(regulatory.obligations_by_type).length > 0 ? (
                  <div className="space-y-2">
                    {Object.entries(regulatory.obligations_by_type).map(([type, count]) => (
                      <div key={type} className="flex items-center justify-between">
                        <span className="text-sm capitalize">{type.replace(/_/g, " ")}</span>
                        <span className="text-sm font-semibold">{count}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No obligation data yet.</p>
                )}
              </div>
              <div>
                <h4 className="mb-3 text-sm font-semibold text-muted-foreground">By Entity</h4>
                {Object.keys(regulatory.obligations_by_entity).length > 0 ? (
                  <div className="space-y-2">
                    {Object.entries(regulatory.obligations_by_entity).map(([entity, count]) => (
                      <div key={entity} className="flex items-center justify-between">
                        <span className="text-sm">{entity}</span>
                        <span className="text-sm font-semibold">{count}</span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">No obligation data yet.</p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
