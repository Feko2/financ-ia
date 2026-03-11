"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";

const statusVariant = (s: string) => {
  switch (s) {
    case "completed": return "success" as const;
    case "processing": return "warning" as const;
    case "failed": return "danger" as const;
    default: return "secondary" as const;
  }
};

export default function DocumentsPage() {
  const [page, setPage] = useState(1);
  const { data } = useQuery({
    queryKey: ["documents", page],
    queryFn: () => api.documents.list({ page: String(page) }),
  });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Documents</h1>
        <p className="mt-1 text-muted-foreground">
          All ingested documents from Banxico, CNBV, BMV, financial news, and DOF.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Document Library</CardTitle>
          <CardDescription>
            {data ? `${data.total} documents total` : "Loading..."}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {data && data.items.length > 0 ? (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left text-muted-foreground">
                      <th className="pb-3 pr-4 font-medium">Title</th>
                      <th className="pb-3 pr-4 font-medium">Source</th>
                      <th className="pb-3 pr-4 font-medium">Module</th>
                      <th className="pb-3 pr-4 font-medium">Status</th>
                      <th className="pb-3 font-medium">Date</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {data.items.map((doc) => (
                      <tr key={doc.id} className="hover:bg-muted/50">
                        <td className="py-3 pr-4">
                          <span className="font-medium">{doc.title}</span>
                          {doc.summary && (
                            <p className="mt-0.5 text-xs text-muted-foreground line-clamp-1">{doc.summary}</p>
                          )}
                        </td>
                        <td className="py-3 pr-4">
                          <Badge variant="outline">{doc.source}</Badge>
                        </td>
                        <td className="py-3 pr-4">
                          <Badge variant="secondary">{doc.module}</Badge>
                        </td>
                        <td className="py-3 pr-4">
                          <Badge variant={statusVariant(doc.processing_status)}>
                            {doc.processing_status}
                          </Badge>
                        </td>
                        <td className="py-3 text-muted-foreground">
                          {doc.publication_date
                            ? new Date(doc.publication_date).toLocaleDateString()
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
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
            <p className="text-sm text-muted-foreground">No documents ingested yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
