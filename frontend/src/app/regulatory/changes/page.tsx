"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { ExternalLink, FileText } from "lucide-react";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { api } from "@/lib/api";

export default function RegulatoryChangesPage() {
  const { data: changes } = useQuery({
    queryKey: ["reg-changes"],
    queryFn: api.regulatory.changes,
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-2xl font-bold tracking-tight font-headline">
          Regulatory Changes
        </h1>
        <p className="text-xs text-muted-foreground mt-0.5">
          What&apos;s new from CNBV, Banxico, and DOF — summarized with
          highlighted obligation changes.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-3.5 w-3.5" /> Change Feed
          </CardTitle>
          {changes && (
            <span className="text-[10px] font-data text-muted-foreground">
              {changes.length} change{changes.length !== 1 ? "s" : ""}
            </span>
          )}
        </CardHeader>
        <CardContent className="p-0">
          {changes && changes.length > 0 ? (
            <div className="divide-y divide-border">
              {changes.map((change) => (
                <div
                  key={change.id}
                  className="px-4 py-3 hover:bg-muted/30 transition-colors"
                >
                  <div className="flex items-start justify-between gap-2 mb-1.5">
                    <Link
                      href={`/documents/${change.document_id}`}
                      className="text-xs font-medium text-foreground hover:text-primary hover:underline inline-flex items-center gap-1"
                    >
                      {change.document_title}
                      <ExternalLink className="h-2.5 w-2.5 text-muted-foreground" />
                    </Link>
                    <span className="shrink-0 text-[10px] text-muted-foreground font-data">
                      {new Date(change.created_at).toLocaleDateString(
                        "en-US",
                        { month: "short", day: "numeric" }
                      )}
                    </span>
                  </div>
                  <p className="text-xs leading-relaxed text-foreground/90 border-l-2 border-primary/30 pl-2">
                    {change.change_summary}
                  </p>
                  <div className="mt-1.5 flex gap-3">
                    {change.new_obligations &&
                      Object.keys(change.new_obligations).length > 0 && (
                        <span className="text-[10px] font-semibold text-positive">
                          + New obligations added
                        </span>
                      )}
                    {change.removed_obligations &&
                      Object.keys(change.removed_obligations).length >
                        0 && (
                        <span className="text-[10px] font-semibold text-negative">
                          - Obligations removed
                        </span>
                      )}
                    {change.modified_obligations &&
                      Object.keys(change.modified_obligations).length >
                        0 && (
                        <span className="text-[10px] font-semibold text-warning">
                          ~ Obligations modified
                        </span>
                      )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="px-4 py-8 text-center text-xs text-muted-foreground">
              No regulatory changes tracked yet.
            </p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
