"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

export default function ObligationsPage() {
  const [page, setPage] = useState(1);
  const { data } = useQuery({
    queryKey: ["obligations", page],
    queryFn: () => api.regulatory.obligations({ page: String(page) }),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Obligation Register</h1>
        <p className="mt-1 text-muted-foreground">
          Structured obligations extracted from CNBV, Banxico, and DOF regulatory documents.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>All Obligations</CardTitle>
          <CardDescription>
            {data ? `${data.total} total obligations` : "Loading..."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {data && data.items.length > 0 ? (
            <>
              <div className="space-y-4">
                {data.items.map((ob) => (
                  <div key={ob.id} className="rounded-lg border border-border p-4">
                    <div className="flex flex-wrap items-center gap-2 mb-2">
                      <Badge variant={ob.severity === "high" || ob.severity === "critical" ? "warning" : "secondary"}>
                        {ob.severity}
                      </Badge>
                      <Badge variant="outline" className="capitalize">
                        {ob.obligation_type.replace(/_/g, " ")}
                      </Badge>
                      <Badge variant="secondary">{ob.affected_entity_type}</Badge>
                      {ob.status === "active" && <Badge variant="success">active</Badge>}
                    </div>
                    <p className="text-sm leading-relaxed">{ob.text}</p>
                    <div className="mt-3 flex flex-wrap gap-4 text-xs text-muted-foreground">
                      {ob.deadline && <span>Deadline: <strong className="text-foreground">{ob.deadline}</strong></span>}
                      {ob.frequency && <span>Frequency: <strong className="text-foreground">{ob.frequency}</strong></span>}
                      <span>Source: {ob.document_title}</span>
                    </div>
                  </div>
                ))}
              </div>

              {data.total > data.page_size && (
                <div className="mt-6 flex items-center justify-center gap-2">
                  <button
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    disabled={page === 1}
                    className="rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-muted disabled:opacity-50"
                  >
                    Previous
                  </button>
                  <span className="text-sm text-muted-foreground">
                    Page {data.page} of {Math.ceil(data.total / data.page_size)}
                  </span>
                  <button
                    onClick={() => setPage((p) => p + 1)}
                    disabled={page >= Math.ceil(data.total / data.page_size)}
                    className="rounded-lg border border-border px-3 py-1.5 text-sm hover:bg-muted disabled:opacity-50"
                  >
                    Next
                  </button>
                </div>
              )}
            </>
          ) : (
            <p className="text-sm text-muted-foreground">No obligations extracted yet. Ingest regulatory documents to begin.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
