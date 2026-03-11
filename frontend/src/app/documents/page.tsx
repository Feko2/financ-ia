"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import Link from "next/link";
import { BookOpen, ExternalLink } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

const statusVariant = (s: string) => {
  switch (s) {
    case "completed":
      return "success" as const;
    case "processing":
      return "warning" as const;
    case "failed":
      return "danger" as const;
    default:
      return "secondary" as const;
  }
};

export default function DocumentsPage() {
  const [page, setPage] = useState(1);
  const { data } = useQuery({
    queryKey: ["documents", page],
    queryFn: () => api.documents.list({ page: String(page) }),
  });

  return (
    <div className="space-y-4">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight font-headline">
            Document Library
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            All ingested documents from Banxico, CNBV, BMV, financial news, and
            DOF.
          </p>
        </div>
        {data && (
          <span className="text-[10px] font-data text-muted-foreground">
            {data.total} total
          </span>
        )}
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BookOpen className="h-3.5 w-3.5" />
            Documents
          </CardTitle>
          {data && (
            <span className="text-[10px] font-data text-muted-foreground">
              Page {data.page} of {Math.ceil(data.total / data.page_size)}
            </span>
          )}
        </CardHeader>
        <CardContent className="p-0">
          {data && data.items.length > 0 ? (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-xs">
                  <thead>
                    <tr className="border-b border-border text-left">
                      <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Title
                      </th>
                      <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Source
                      </th>
                      <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Module
                      </th>
                      <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Status
                      </th>
                      <th className="px-4 py-2.5 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                        Date
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {data.items.map((doc) => (
                      <tr
                        key={doc.id}
                        className="hover:bg-muted/30 transition-colors"
                      >
                        <td className="px-4 py-2.5">
                          <Link
                            href={`/documents/${doc.id}`}
                            className="font-medium text-foreground hover:text-primary hover:underline"
                          >
                            {doc.title}
                          </Link>
                          {doc.summary && (
                            <p className="mt-0.5 text-[10px] text-muted-foreground line-clamp-1">
                              {doc.summary}
                            </p>
                          )}
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge
                            variant="outline"
                            className="text-[10px] px-1.5 py-0"
                          >
                            {doc.source}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge
                            variant="secondary"
                            className="text-[10px] px-1.5 py-0"
                          >
                            {doc.module}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5">
                          <Badge
                            variant={statusVariant(doc.processing_status)}
                            className="text-[10px] px-1.5 py-0"
                          >
                            {doc.processing_status}
                          </Badge>
                        </td>
                        <td className="px-4 py-2.5 text-muted-foreground font-data">
                          {doc.publication_date
                            ? new Date(
                                doc.publication_date
                              ).toLocaleDateString("en-US", {
                                month: "short",
                                day: "numeric",
                                year: "numeric",
                              })
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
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
              No documents ingested yet.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
