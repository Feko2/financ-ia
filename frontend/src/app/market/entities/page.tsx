"use client";

import { useQuery } from "@tanstack/react-query";
import { BarChart3 } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function EntitiesPage() {
  const { data: entities } = useQuery({
    queryKey: ["entities"],
    queryFn: () => api.market.entities(),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Entity Tracker
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Companies, institutions, and sectors across all analyzed documents.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-3.5 w-3.5" /> Tracked Entities
          </CardTitle>
          {entities && (
            <span className="text-[10px] font-data text-muted-foreground">
              {entities.length} entities
            </span>
          )}
        </CardHeader>
        <CardContent className="p-0">
          {entities && entities.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border text-left">
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Name
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Type
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                      Sector
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground text-right">
                      Mentions
                    </th>
                    <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground text-right">
                      Sentiment
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {entities.map((entity) => (
                    <tr
                      key={entity.entity_id}
                      className="hover:bg-muted/30 transition-colors"
                    >
                      <td className="px-4 py-2.5 font-medium">
                        {entity.name}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge
                          variant="secondary"
                          className="text-[10px] px-1.5 py-0"
                        >
                          {entity.entity_type}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5">
                        {entity.sector ? (
                          <Badge
                            variant="outline"
                            className="text-[10px] px-1.5 py-0 capitalize"
                          >
                            {entity.sector.replace(/_/g, " ")}
                          </Badge>
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-right font-data font-semibold">
                        {entity.mention_count}
                      </td>
                      <td className="px-4 py-2.5 text-right">
                        {entity.avg_sentiment !== null ? (
                          <span
                            className={cn(
                              "font-bold font-data",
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
                        ) : (
                          <span className="text-muted-foreground">—</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="px-4 py-8 text-center text-xs text-muted-foreground">
              No entities tracked yet.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
