"use client";

import { useQuery } from "@tanstack/react-query";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

export default function EntitiesPage() {
  const { data: entities } = useQuery({ queryKey: ["entities"], queryFn: () => api.market.entities() });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Entity Tracker</h1>
        <p className="mt-1 text-muted-foreground">
          Companies, institutions, and sectors mentioned across all analyzed documents.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Tracked Entities</CardTitle>
          <CardDescription>Ranked by mention frequency with associated sentiment</CardDescription>
        </CardHeader>
        <CardContent>
          {entities && entities.length > 0 ? (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {entities.map((entity) => (
                <div key={entity.entity_id} className="rounded-lg border border-border p-4 transition-colors hover:bg-muted/50">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold">{entity.name}</h3>
                      <div className="mt-1 flex gap-1.5">
                        <Badge variant="secondary" className="text-[10px]">{entity.entity_type}</Badge>
                        {entity.sector && (
                          <Badge variant="outline" className="text-[10px] capitalize">
                            {entity.sector.replace(/_/g, " ")}
                          </Badge>
                        )}
                      </div>
                    </div>
                    {entity.avg_sentiment !== null && (
                      <span
                        className={`text-lg font-bold ${entity.avg_sentiment > 0 ? "text-emerald-600" : "text-red-600"}`}
                      >
                        {entity.avg_sentiment > 0 ? "+" : ""}
                        {entity.avg_sentiment.toFixed(2)}
                      </span>
                    )}
                  </div>
                  <div className="mt-3 flex items-center gap-2 text-xs text-muted-foreground">
                    <span className="font-medium text-foreground">{entity.mention_count}</span> mentions
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No entities tracked yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
