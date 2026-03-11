"use client";

import { useQuery } from "@tanstack/react-query";
import { FileText } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { api } from "@/lib/api";

export default function RegulatoryChangesPage() {
  const { data: changes } = useQuery({ queryKey: ["reg-changes"], queryFn: api.regulatory.changes });

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Regulatory Changes</h1>
        <p className="mt-1 text-muted-foreground">
          What&apos;s new from CNBV, Banxico, and DOF — summarized with highlighted obligation changes.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" /> Change Feed
          </CardTitle>
          <CardDescription>Most recent regulatory document changes</CardDescription>
        </CardHeader>
        <CardContent>
          {changes && changes.length > 0 ? (
            <div className="space-y-6">
              {changes.map((change) => (
                <div key={change.id} className="rounded-lg border border-border p-4">
                  <div className="flex items-start justify-between">
                    <h3 className="font-semibold">{change.document_title}</h3>
                    <span className="shrink-0 text-xs text-muted-foreground">
                      {new Date(change.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed">{change.change_summary}</p>
                  {change.new_obligations && Object.keys(change.new_obligations).length > 0 && (
                    <div className="mt-3">
                      <span className="text-xs font-medium text-emerald-600">New obligations added</span>
                    </div>
                  )}
                  {change.removed_obligations && Object.keys(change.removed_obligations).length > 0 && (
                    <div className="mt-1">
                      <span className="text-xs font-medium text-red-600">Obligations removed</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No regulatory changes tracked yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
