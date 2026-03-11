"use client";

import type { SentimentTimeline } from "@/lib/api";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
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
      <div className="flex h-48 items-center justify-center text-xs text-muted-foreground font-data">
        No sentiment data yet. Ingest documents to see trends.
      </div>
    );
  }

  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
        <defs>
          <linearGradient id="sentPositive" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="var(--positive)" stopOpacity={0.4} />
            <stop offset="100%" stopColor="var(--positive)" stopOpacity={0.02} />
          </linearGradient>
          <linearGradient id="sentNegative" x1="0" y1="1" x2="0" y2="0">
            <stop offset="0%" stopColor="var(--negative)" stopOpacity={0.4} />
            <stop offset="100%" stopColor="var(--negative)" stopOpacity={0.02} />
          </linearGradient>
        </defs>
        <CartesianGrid
          strokeDasharray="1 4"
          stroke="var(--border)"
          vertical={false}
        />
        <XAxis
          dataKey="date"
          tick={{ fill: "var(--muted-foreground)", fontSize: 10, fontFamily: "var(--font-mono)" }}
          axisLine={{ stroke: "var(--border)" }}
          tickLine={false}
        />
        <YAxis
          domain={[-1, 1]}
          ticks={[-1, -0.5, 0, 0.5, 1]}
          tick={{ fill: "var(--muted-foreground)", fontSize: 10, fontFamily: "var(--font-mono)" }}
          axisLine={false}
          tickLine={false}
        />
        <ReferenceLine y={0} stroke="var(--border)" strokeWidth={1} />
        <Tooltip
          contentStyle={{
            backgroundColor: "var(--card)",
            border: "1px solid var(--border)",
            borderRadius: "4px",
            fontSize: "11px",
            fontFamily: "var(--font-mono)",
          }}
          formatter={(value) => {
            const v = Number(value);
            return [v >= 0 ? `+${v.toFixed(3)}` : v.toFixed(3), "Sentiment"];
          }}
        />
        <Area
          type="monotone"
          dataKey="avg_score"
          stroke="var(--positive)"
          strokeWidth={1.5}
          fill="url(#sentPositive)"
          name="Avg Sentiment"
          baseValue={0}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
