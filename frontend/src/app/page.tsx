"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  ExternalLink,
  FileText,
  Scale,
  Shield,
} from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { TickerBar, type TickerItem } from "@/components/charts/ticker-bar";
import { SentimentChart } from "@/components/charts/sentiment-chart";
import { SectorHeatmap } from "@/components/charts/sector-heatmap";
import { api, type EntitySummary } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function OverviewPage() {
  const { data: market } = useQuery({
    queryKey: ["market-overview"],
    queryFn: api.market.overview,
  });
  const { data: regulatory } = useQuery({
    queryKey: ["reg-overview"],
    queryFn: api.regulatory.overview,
  });

  const tickerItems: TickerItem[] = [
    {
      label: "Documents",
      value: market?.total_documents ?? "—",
      icon: FileText,
      suffix: "analyzed",
    },
    {
      label: "Avg Sentiment",
      value: market?.avg_sentiment != null ? (market.avg_sentiment >= 0 ? "+" : "") + market.avg_sentiment.toFixed(3) : "—",
      trend: market?.avg_sentiment
        ? market.avg_sentiment > 0
          ? "up"
          : market.avg_sentiment < 0
            ? "down"
            : "neutral"
        : "neutral",
    },
    {
      label: "Risk Signals",
      value: market?.risk_signal_count ?? "—",
      icon: Shield,
      trend: (market?.risk_signal_count ?? 0) > 5 ? "down" : "neutral",
    },
    {
      label: "Obligations",
      value: regulatory?.active_obligations ?? "—",
      icon: Scale,
      suffix: "active",
    },
  ];

  return (
    <div className="space-y-4">
      {/* Page header */}
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight font-headline">
            Market & Regulatory Intelligence
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Mexican financial ecosystem — real-time analysis
          </p>
        </div>
        <span className="text-[10px] font-data text-muted-foreground">
          Last updated{" "}
          {new Date().toLocaleTimeString("en-US", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </span>
      </div>

      {/* Ticker bar */}
      <TickerBar items={tickerItems} />

      {/* Main grid: 3-column Bloomberg mosaic */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* Left column: Sentiment timeline (spans 2 cols) */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Sentiment Timeline</CardTitle>
          </CardHeader>
          <CardContent>
            <SentimentChart data={market?.sentiment_timeline ?? []} />
          </CardContent>
        </Card>

        {/* Right column: Sector Heatmap */}
        <Card>
          <CardHeader>
            <CardTitle>Sector Map</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <SectorHeatmap data={market?.sector_heatmap ?? []} />
          </CardContent>
        </Card>
      </div>

      {/* Second row: Entities + Risk signals */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        {/* Top Entities */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-3.5 w-3.5" /> Top Entities
            </CardTitle>
            <Link
              href="/market/entities"
              className="text-[10px] text-primary hover:underline flex items-center gap-0.5"
            >
              View all <ArrowRight className="h-2.5 w-2.5" />
            </Link>
          </CardHeader>
          <CardContent className="p-0">
            {market?.top_entities && market.top_entities.length > 0 ? (
              <div className="divide-y divide-border">
                {market.top_entities.slice(0, 8).map((entity) => (
                  <EntityRow key={entity.entity_id} entity={entity} />
                ))}
              </div>
            ) : (
              <p className="px-4 py-8 text-center text-xs text-muted-foreground">
                No entity data yet.
              </p>
            )}
          </CardContent>
        </Card>

        {/* Risk Signals */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-3.5 w-3.5" /> Risk Signals
            </CardTitle>
            <Link
              href="/market/risks"
              className="text-[10px] text-primary hover:underline flex items-center gap-0.5"
            >
              View all <ArrowRight className="h-2.5 w-2.5" />
            </Link>
          </CardHeader>
          <CardContent className="p-0">
            {market?.recent_risk_signals &&
            market.recent_risk_signals.length > 0 ? (
              <div className="divide-y divide-border">
                {market.recent_risk_signals.slice(0, 5).map((signal) => (
                  <div
                    key={signal.id}
                    className="px-4 py-3 hover:bg-muted/30 transition-colors"
                  >
                    <div className="flex items-center gap-2 mb-1">
                      {signal.severity === "critical" && (
                        <AlertTriangle className="h-3 w-3 text-negative shrink-0" />
                      )}
                      <Badge
                        variant={
                          signal.severity === "critical"
                            ? "danger"
                            : signal.severity === "high"
                              ? "warning"
                              : "secondary"
                        }
                        className="text-[10px] px-1.5 py-0"
                      >
                        {signal.severity}
                      </Badge>
                      <Badge
                        variant="outline"
                        className="text-[10px] px-1.5 py-0"
                      >
                        {signal.category}
                      </Badge>
                    </div>
                    {/* Evidence: the actual risk text */}
                    <p className="text-xs leading-relaxed text-foreground/90 border-l-2 border-warning/50 pl-2 my-1.5">
                      {signal.text.slice(0, 200)}
                      {signal.text.length > 200 ? "..." : ""}
                    </p>
                    {/* Source link with deep-link to highlighted annotation */}
                    <Link
                      href={`/documents/${signal.document_id}?type=risk&annotationId=${signal.id}`}
                      className="inline-flex items-center gap-1 text-[10px] text-primary hover:underline font-medium"
                    >
                      <ExternalLink className="h-2.5 w-2.5" />
                      {signal.document_title ?? `Doc #${signal.document_id}`}
                    </Link>
                  </div>
                ))}
              </div>
            ) : (
              <p className="px-4 py-8 text-center text-xs text-muted-foreground">
                No risk signals detected yet.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Regulatory Wire */}
      {regulatory && (
        <Card>
          <CardHeader>
            <CardTitle>Regulatory Wire</CardTitle>
            <Link
              href="/regulatory"
              className="text-[10px] text-primary hover:underline flex items-center gap-0.5"
            >
              Full view <ArrowRight className="h-2.5 w-2.5" />
            </Link>
          </CardHeader>
          <CardContent>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <h4 className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground mb-2">
                  By Type
                </h4>
                {Object.keys(regulatory.obligations_by_type).length > 0 ? (
                  <div className="space-y-1">
                    {Object.entries(regulatory.obligations_by_type).map(
                      ([type, count]) => (
                        <div
                          key={type}
                          className="flex items-center justify-between py-1"
                        >
                          <span className="text-xs capitalize">
                            {type.replace(/_/g, " ")}
                          </span>
                          <span className="text-xs font-bold font-data">
                            {count}
                          </span>
                        </div>
                      )
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    No obligation data yet.
                  </p>
                )}
              </div>
              <div>
                <h4 className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground mb-2">
                  By Entity
                </h4>
                {Object.keys(regulatory.obligations_by_entity).length > 0 ? (
                  <div className="space-y-1">
                    {Object.entries(regulatory.obligations_by_entity).map(
                      ([entity, count]) => (
                        <div
                          key={entity}
                          className="flex items-center justify-between py-1"
                        >
                          <span className="text-xs">{entity}</span>
                          <span className="text-xs font-bold font-data">
                            {count}
                          </span>
                        </div>
                      )
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    No obligation data yet.
                  </p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function EntityRow({ entity }: { entity: EntitySummary }) {
  const [expanded, setExpanded] = useState(false);

  const { data: mentions, isLoading } = useQuery({
    queryKey: ["entity-mentions", entity.entity_id],
    queryFn: () => api.market.entityMentions(entity.entity_id),
    enabled: expanded,
  });

  const uniqueDocs = mentions
    ? Array.from(
        new Map(
          mentions.map((m) => [
            m.document_id,
            {
              id: m.document_id,
              title: m.document_title,
              snippet: m.context_snippet,
              sentiment: m.sentiment_score,
            },
          ])
        ).values()
      )
    : [];

  return (
    <div>
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between px-4 py-2.5 hover:bg-muted/30 transition-colors"
      >
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-sm font-medium truncate">{entity.name}</span>
          <Badge
            variant="outline"
            className="shrink-0 text-[10px] px-1.5 py-0"
          >
            {entity.entity_type}
          </Badge>
        </div>
        <div className="flex items-center gap-3 shrink-0">
          <span className="text-[10px] text-muted-foreground font-data">
            {entity.mention_count} mentions
          </span>
          {entity.avg_sentiment !== null && (
            <span
              className={cn(
                "text-sm font-bold font-data",
                entity.avg_sentiment > 0
                  ? "text-positive"
                  : entity.avg_sentiment < 0
                    ? "text-negative"
                    : "text-muted-foreground"
              )}
            >
              {entity.avg_sentiment >= 0 ? "+" : ""}
              {entity.avg_sentiment.toFixed(2)}
            </span>
          )}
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
        </div>
      </button>

      {expanded && (
        <div className="border-t border-border bg-muted/20 divide-y divide-border">
          {isLoading ? (
            <div className="flex items-center justify-center py-4">
              <div className="h-3 w-3 animate-spin rounded-full border-2 border-primary border-t-transparent" />
            </div>
          ) : uniqueDocs.length > 0 ? (
            uniqueDocs.map((doc) => (
              <div
                key={doc.id}
                className="px-4 py-2.5 hover:bg-muted/30 transition-colors"
              >
                <div className="flex items-center gap-2">
                  <Link
                    href={`/documents/${doc.id}`}
                    className="text-xs font-medium text-primary hover:underline truncate"
                  >
                    {doc.title}
                  </Link>
                  {doc.sentiment != null && (
                    <span
                      className={cn(
                        "text-[10px] font-data font-semibold shrink-0",
                        doc.sentiment > 0
                          ? "text-positive"
                          : doc.sentiment < 0
                            ? "text-negative"
                            : "text-muted-foreground"
                      )}
                    >
                      {doc.sentiment >= 0 ? "+" : ""}
                      {doc.sentiment.toFixed(2)}
                    </span>
                  )}
                </div>
                {/* Context snippet as inline evidence */}
                {doc.snippet && (
                  <p className="mt-1 text-[11px] text-muted-foreground leading-relaxed border-l-2 border-primary/30 pl-2 line-clamp-2">
                    &ldquo;{doc.snippet}&rdquo;
                  </p>
                )}
              </div>
            ))
          ) : (
            <p className="px-4 py-4 text-center text-[10px] text-muted-foreground">
              No documents found.
            </p>
          )}
        </div>
      )}
    </div>
  );
}
