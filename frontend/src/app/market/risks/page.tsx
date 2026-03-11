"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { AlertTriangle, ExternalLink, Shield } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

const severityVariant = (s: string) => {
  switch (s) {
    case "critical":
      return "danger" as const;
    case "high":
      return "warning" as const;
    case "medium":
      return "secondary" as const;
    default:
      return "outline" as const;
  }
};

export default function RiskSignalsPage() {
  const { data: risks } = useQuery({
    queryKey: ["risks"],
    queryFn: () => api.market.risks(),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Risk Signals
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Financial risk phrases extracted and classified from analyzed
          documents.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-3.5 w-3.5" /> Risk Signal Feed
          </CardTitle>
          {risks && (
            <span className="text-[10px] font-data text-muted-foreground">
              {risks.length} signals
            </span>
          )}
        </CardHeader>
        <CardContent className="p-0">
          {risks && risks.length > 0 ? (
            <div className="divide-y divide-border">
              {risks.map((signal) => (
                <div
                  key={signal.id}
                  className="px-4 py-3 hover:bg-muted/30 transition-colors"
                >
                  <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                    {signal.severity === "critical" && (
                      <AlertTriangle className="h-3 w-3 text-negative shrink-0" />
                    )}
                    <Badge
                      variant={severityVariant(signal.severity)}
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
                    {signal.entity_name && (
                      <Badge
                        variant="secondary"
                        className="text-[10px] px-1.5 py-0"
                      >
                        {signal.entity_name}
                      </Badge>
                    )}
                    <span className="ml-auto text-[10px] text-muted-foreground font-data">
                      {new Date(signal.created_at).toLocaleDateString(
                        "en-US",
                        { month: "short", day: "numeric" }
                      )}
                    </span>
                  </div>
                  {/* Evidence text */}
                  <p className="text-xs leading-relaxed text-foreground/90 border-l-2 border-warning/50 pl-2 my-1.5">
                    {signal.text}
                  </p>
                  {/* Source document deep-link */}
                  <Link
                    href={`/documents/${signal.document_id}?type=risk&annotationId=${signal.id}`}
                    className="inline-flex items-center gap-1 text-[10px] text-primary hover:underline font-medium"
                  >
                    <ExternalLink className="h-2.5 w-2.5" />
                    {signal.document_title ?? `Doc #${signal.document_id}`}
                    <span className="text-muted-foreground">
                      — view in context
                    </span>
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
  );
}
