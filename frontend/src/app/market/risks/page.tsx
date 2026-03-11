"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

const severityVariant = (s: string) => {
  switch (s) {
    case "critical": return "danger" as const;
    case "high": return "warning" as const;
    case "medium": return "secondary" as const;
    default: return "outline" as const;
  }
};

export default function RiskSignalsPage() {
  const { data: risks } = useQuery({ queryKey: ["risks"], queryFn: () => api.market.risks() });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Risk Signals</h1>
        <p className="mt-1 text-muted-foreground">
          Financial risk phrases extracted and classified from analyzed documents.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Risk Signal Feed</CardTitle>
          <CardDescription>Classified by category and severity</CardDescription>
        </CardHeader>
        <CardContent>
          {risks && risks.length > 0 ? (
            <div className="space-y-4">
              {risks.map((signal) => (
                <div key={signal.id} className="rounded-lg border border-border p-4 hover:bg-muted/30 transition-colors">
                  <div className="flex flex-wrap items-center gap-2 mb-2">
                    <Badge variant={severityVariant(signal.severity)}>{signal.severity}</Badge>
                    <Badge variant="outline">{signal.category}</Badge>
                    {signal.entity_name && (
                      <Badge variant="secondary">{signal.entity_name}</Badge>
                    )}
                  </div>
                  <p className="text-sm leading-relaxed">{signal.text}</p>
                  <div className="mt-2 flex items-center gap-3 text-xs text-muted-foreground">
                    <span>{signal.document_title}</span>
                    <span>{new Date(signal.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No risk signals detected yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
