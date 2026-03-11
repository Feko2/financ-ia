"use client";

import { cn } from "@/lib/utils";
import {
  BarChart3,
  BookOpen,
  Calendar,
  FileText,
  Home,
  Scale,
  Search,
  Shield,
  TrendingUp,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const navigation = [
  { name: "Overview", href: "/", icon: Home },
  {
    section: "Market Intelligence",
    items: [
      { name: "Sentiment", href: "/market", icon: TrendingUp },
      { name: "Entities", href: "/market/entities", icon: BarChart3 },
      { name: "Risk Signals", href: "/market/risks", icon: Shield },
    ],
  },
  {
    section: "Regulatory Intelligence",
    items: [
      { name: "Obligations", href: "/regulatory", icon: Scale },
      { name: "Deadlines", href: "/regulatory/calendar", icon: Calendar },
      { name: "Changes", href: "/regulatory/changes", icon: FileText },
    ],
  },
  {
    section: "Tools",
    items: [
      { name: "Search & Ask", href: "/search", icon: Search },
      { name: "Documents", href: "/documents", icon: BookOpen },
    ],
  },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed inset-y-0 left-0 z-50 flex w-64 flex-col bg-sidebar text-sidebar-foreground">
      <div className="flex h-16 items-center gap-2 border-b border-white/10 px-6">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-bold text-sm">
          F
        </div>
        <div>
          <span className="text-lg font-bold tracking-tight">Financ.ia</span>
          <p className="text-[10px] uppercase tracking-widest text-sidebar-foreground/50">
            Mexican Fintech AI
          </p>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3 py-4">
        {navigation.map((item, i) => {
          if ("href" in item) {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-white/10 text-white font-medium"
                    : "text-sidebar-foreground/70 hover:bg-white/5 hover:text-white"
                )}
              >
                <Icon className="h-4 w-4" />
                {item.name}
              </Link>
            );
          }

          return (
            <div key={item.section} className={cn("mt-6", i === 0 && "mt-0")}>
              <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-sidebar-foreground/40">
                {item.section}
              </p>
              {item.items.map((sub) => {
                const Icon = sub.icon;
                const active = pathname === sub.href;
                return (
                  <Link
                    key={sub.href}
                    href={sub.href}
                    className={cn(
                      "flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors",
                      active
                        ? "bg-white/10 text-white font-medium"
                        : "text-sidebar-foreground/70 hover:bg-white/5 hover:text-white"
                    )}
                  >
                    <Icon className="h-4 w-4" />
                    {sub.name}
                  </Link>
                );
              })}
            </div>
          );
        })}
      </nav>

      <div className="border-t border-white/10 px-4 py-3">
        <p className="text-[10px] text-sidebar-foreground/40">
          Powered by Llama 3.1 + spaCy
        </p>
      </div>
    </aside>
  );
}
