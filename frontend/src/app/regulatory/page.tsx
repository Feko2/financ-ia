"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import Link from "next/link";
import { ExternalLink, Scale } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export default function ObligationsPage() {
  const [page, setPage] = useState(1);
  const { data } = useQuery({
    queryKey: ["obligations", page],
    queryFn: () => api.regulatory.obligations({ page: String(page) }),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Obligation Register
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          Structured obligations extracted from CNBV, Banxico, and DOF
          regulatory documents.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Scale className="h-3.5 w-3.5" /> All Obligations
          </CardTitle>
          {data && (
            <span className="text-[10px] font-data text-muted-foreground">
              {data.total} total
            </span>
          )}
        </CardHeader>
        <CardContent className="p-0">
          {data && data.items.length > 0 ? (
            <>
              <div className="divide-y divide-border">
                {data.items.map((ob) => (
                  <div
                    key={ob.id}
                    className="px-4 py-3 hover:bg-muted/30 transition-colors"
                  >
                    <div className="flex flex-wrap items-center gap-1.5 mb-1.5">
                      <Badge
                        variant={
                          ob.severity === "high" ||
                          ob.severity === "critical"
                            ? "warning"
                            : "secondary"
                        }
                        className="text-[10px] px-1.5 py-0"
                      >
                        {ob.severity}
                      </Badge>
                      <Badge
                        variant="outline"
                        className="capitalize text-[10px] px-1.5 py-0"
                      >
                        {ob.obligation_type.replace(/_/g, " ")}
                      </Badge>
                      <Badge
                        variant="secondary"
                        className="text-[10px] px-1.5 py-0"
                      >
                        {ob.affected_entity_type}
                      </Badge>
                      {ob.status === "active" && (
                        <Badge
                          variant="success"
                          className="text-[10px] px-1.5 py-0"
                        >
                          active
                        </Badge>
                      )}
                    </div>
                    <p className="text-xs leading-relaxed text-foreground/90 border-l-2 border-primary/30 pl-2">
                      {ob.text}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-3 text-[10px] text-muted-foreground">
                      {ob.deadline && (
                        <span>
                          Deadline:{" "}
                          <strong className="text-foreground font-data">
                            {ob.deadline}
                          </strong>
                        </span>
                      )}
                      {ob.frequency && (
                        <span>
                          Frequency:{" "}
                          <strong className="text-foreground font-data">
                            {ob.frequency}
                          </strong>
                        </span>
                      )}
                      <Link
                        href={`/documents/${ob.document_id}?type=obligation&annotationId=${ob.id}`}
                        className="inline-flex items-center gap-0.5 text-primary hover:underline font-medium"
                      >
                        <ExternalLink className="h-2.5 w-2.5" />
                        {ob.document_title ?? `Doc #${ob.document_id}`}
                      </Link>
                    </div>
                  </div>
                ))}
              </div>

              {data.total > data.page_size && (
                <div className="flex items-center justify-center gap-2 border-t border-border py-2.5">
                  <button
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page === 1}
                    className={cn(
                      "rounded border border-border px-2.5 py-1 text-[10px] font-medium transition-colors",
                      page === 1
                        ? "opacity-40 cursor-not-allowed"
                        : "hover:bg-muted"
                    )}
                  >
                    Prev
                  </button>
                  <span className="text-[10px] text-muted-foreground font-data">
                    {data.page} / {Math.ceil(data.total / data.page_size)}
                  </span>
                  <button
                    onClick={() => setPage((p) => p + 1)}
                    disabled={
                      page >= Math.ceil(data.total / data.page_size)
                    }
                    className={cn(
                      "rounded border border-border px-2.5 py-1 text-[10px] font-medium transition-colors",
                      page >= Math.ceil(data.total / data.page_size)
                        ? "opacity-40 cursor-not-allowed"
                        : "hover:bg-muted"
                    )}
                  >
                    Next
                  </button>
                </div>
              )}
            </>
          ) : (
            <p className="px-4 py-8 text-center text-xs text-muted-foreground">
              No obligations extracted yet. Ingest regulatory documents to
              begin.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
