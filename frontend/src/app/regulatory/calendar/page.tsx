"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { Calendar, Clock, ExternalLink } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

export default function DeadlineCalendarPage() {
  const { data: deadlines } = useQuery({
    queryKey: ["deadlines"],
    queryFn: api.regulatory.deadlines,
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Deadline Calendar
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Regulatory deadlines and reporting frequencies from active
          obligations.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Calendar className="h-3.5 w-3.5" /> Upcoming Deadlines
          </CardTitle>
          {deadlines && (
            <span className="text-[10px] font-data text-muted-foreground">
              {deadlines.length} deadline{deadlines.length !== 1 ? "s" : ""}
            </span>
          )}
        </CardHeader>
        <CardContent className="p-0">
          {deadlines && deadlines.length > 0 ? (
            <div className="divide-y divide-border">
              {deadlines.map((d) => (
                <div
                  key={d.obligation_id}
                  className="flex items-start gap-3 px-4 py-3 hover:bg-muted/30 transition-colors"
                >
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-primary/10 text-primary mt-0.5">
                    <Clock className="h-4 w-4" />
                  </div>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-1.5 mb-1">
                      <span className="text-xs font-bold font-data text-primary">
                        {d.deadline}
                      </span>
                      <Badge
                        variant={
                          d.severity === "high" ||
                          d.severity === "critical"
                            ? "warning"
                            : "secondary"
                        }
                        className="text-[10px] px-1.5 py-0"
                      >
                        {d.severity}
                      </Badge>
                    </div>
                    <p className="text-xs leading-relaxed text-foreground/90 border-l-2 border-primary/30 pl-2">
                      {d.obligation_text}
                    </p>
                    <div className="mt-1.5 flex flex-wrap gap-3 text-[10px] text-muted-foreground">
                      <span>
                        Affects:{" "}
                        <strong className="text-foreground">
                          {d.affected_entity_type}
                        </strong>
                      </span>
                      <Link
                        href={`/documents/${d.document_id}`}
                        className="inline-flex items-center gap-0.5 text-primary hover:underline font-medium"
                      >
                        <ExternalLink className="h-2.5 w-2.5" />
                        {d.document_title}
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="px-4 py-8 text-center text-xs text-muted-foreground">
              No deadlines extracted yet.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
