"use client";

import { useQuery } from "@tanstack/react-query";
import { Calendar, Clock } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

export default function DeadlineCalendarPage() {
  const { data: deadlines } = useQuery({ queryKey: ["deadlines"], queryFn: api.regulatory.deadlines });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Deadline Calendar</h1>
        <p className="mt-1 text-muted-foreground">
          Regulatory deadlines and reporting frequencies extracted from active obligations.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Calendar className="h-5 w-5" /> Upcoming Deadlines
          </CardTitle>
          <CardDescription>Sorted by most recently identified</CardDescription>
        </CardHeader>
        <CardContent>
          {deadlines && deadlines.length > 0 ? (
            <div className="space-y-4">
              {deadlines.map((d) => (
                <div key={d.obligation_id} className="flex items-start gap-4 rounded-lg border border-border p-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10 text-primary">
                    <Clock className="h-5 w-5" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2 mb-1">
                      <span className="text-sm font-semibold text-primary">{d.deadline}</span>
                      <Badge variant={d.severity === "high" || d.severity === "critical" ? "warning" : "secondary"}>
                        {d.severity}
                      </Badge>
                    </div>
                    <p className="text-sm leading-relaxed">{d.obligation_text}</p>
                    <div className="mt-2 flex flex-wrap gap-3 text-xs text-muted-foreground">
                      <span>Affects: <strong className="text-foreground">{d.affected_entity_type}</strong></span>
                      <span>Source: {d.document_title}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No deadlines extracted yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
