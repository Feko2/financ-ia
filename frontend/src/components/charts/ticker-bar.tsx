"use client";

import { cn } from "@/lib/utils";
import type { LucideIcon } from "lucide-react";

export interface TickerItem {
  label: string;
  value: string | number;
  icon?: LucideIcon;
  trend?: "up" | "down" | "neutral";
  suffix?: string;
}

interface Props {
  items: TickerItem[];
}

export function TickerBar({ items }: Props) {
  return (
    <div className="flex items-stretch gap-px overflow-x-auto rounded border border-border bg-border">
      {items.map((item, i) => {
        const Icon = item.icon;
        return (
          <div
            key={i}
            className="flex flex-1 min-w-[140px] items-center gap-3 bg-card px-4 py-2.5"
          >
            {Icon && (
              <Icon className="h-4 w-4 shrink-0 text-muted-foreground" />
            )}
            <div className="min-w-0">
              <p className="text-[10px] uppercase tracking-wider text-muted-foreground truncate">
                {item.label}
              </p>
              <div className="flex items-baseline gap-1.5">
                <span
                  className={cn(
                    "text-lg font-bold font-data leading-tight",
                    item.trend === "up" && "text-positive",
                    item.trend === "down" && "text-negative"
                  )}
                >
                  {item.value}
                </span>
                {item.suffix && (
                  <span className="text-[10px] text-muted-foreground">
                    {item.suffix}
                  </span>
                )}
                {item.trend && item.trend !== "neutral" && (
                  <span
                    className={cn(
                      "text-[10px] font-semibold font-data",
                      item.trend === "up" ? "text-positive" : "text-negative"
                    )}
                  >
                    {item.trend === "up" ? "▲" : "▼"}
                  </span>
                )}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
