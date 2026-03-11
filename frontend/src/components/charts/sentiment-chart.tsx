"use client";

import type { SentimentTimeline } from "@/lib/api";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface Props {
  data: SentimentTimeline[];
}

export function SentimentChart({ data }: Props) {
  if (data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
        No sentiment data yet. Ingest documents to see trends.
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={280}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="sentGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="oklch(0.6 0.18 250)" stopOpacity={0.3} />
            <stop offset="95%" stopColor="oklch(0.6 0.18 250)" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
        <XAxis dataKey="date" className="text-xs" tick={{ fill: "var(--muted-foreground)" }} />
        <YAxis domain={[-1, 1]} className="text-xs" tick={{ fill: "var(--muted-foreground)" }} />
        <Tooltip
          contentStyle={{
            backgroundColor: "var(--card)",
            border: "1px solid var(--border)",
            borderRadius: "8px",
          }}
        />
        <Area
          type="monotone"
          dataKey="avg_score"
          stroke="oklch(0.6 0.18 250)"
          strokeWidth={2}
          fill="url(#sentGrad)"
          name="Avg Sentiment"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
