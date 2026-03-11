"use client";

import { cn } from "@/lib/utils";
import {
  BarChart3,
  BookOpen,
  Calendar,
  ChevronDown,
  FileText,
  Home,
  Scale,
  Search,
  Shield,
  TrendingUp,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState, useRef, useEffect } from "react";

interface NavItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
}

interface NavGroup {
  label: string;
  items: NavItem[];
}

const navGroups: NavGroup[] = [
  {
    label: "Market",
    items: [
      { name: "Sentiment", href: "/market", icon: TrendingUp },
      { name: "Entities", href: "/market/entities", icon: BarChart3 },
      { name: "Risk Signals", href: "/market/risks", icon: Shield },
    ],
  },
  {
    label: "Regulatory",
    items: [
      { name: "Obligations", href: "/regulatory", icon: Scale },
      { name: "Deadlines", href: "/regulatory/calendar", icon: Calendar },
      { name: "Changes", href: "/regulatory/changes", icon: FileText },
    ],
  },
];

const toolItems: NavItem[] = [
  { name: "Search", href: "/search", icon: Search },
  { name: "Documents", href: "/documents", icon: BookOpen },
];

export function TopNav() {
  const pathname = usePathname();

  return (
    <header className="sticky top-0 z-50 border-b border-border bg-card/95 backdrop-blur-sm">
      <div className="mx-auto flex h-12 max-w-[1440px] items-center gap-0 px-4">
        {/* Logo */}
        <Link href="/" className="mr-6 flex items-center gap-2 shrink-0">
          <div className="flex h-7 w-7 items-center justify-center rounded bg-primary text-primary-foreground font-bold text-xs font-headline">
            F
          </div>
          <div className="flex items-baseline gap-1">
            <span className="text-base font-bold tracking-tight font-headline">
              Financ.ia
            </span>
            <span className="hidden sm:inline text-[10px] uppercase tracking-widest text-muted-foreground">
              MX Fintech
            </span>
          </div>
        </Link>

        {/* Divider */}
        <div className="h-6 w-px bg-border mr-2" />

        {/* Overview */}
        <Link
          href="/"
          className={cn(
            "flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium transition-colors rounded-sm",
            pathname === "/"
              ? "bg-primary/10 text-primary"
              : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
          )}
        >
          <Home className="h-3.5 w-3.5" />
          Overview
        </Link>

        {/* Dropdown groups */}
        {navGroups.map((group) => (
          <NavDropdown
            key={group.label}
            label={group.label}
            items={group.items}
            pathname={pathname}
          />
        ))}

        {/* Divider */}
        <div className="h-6 w-px bg-border mx-1" />

        {/* Tool links */}
        {toolItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium transition-colors rounded-sm",
                active
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
              )}
            >
              <Icon className="h-3.5 w-3.5" />
              {item.name}
            </Link>
          );
        })}

        {/* Right side: timestamp */}
        <div className="ml-auto flex items-center gap-3">
          <span className="text-[10px] font-data text-muted-foreground">
            {new Date().toLocaleDateString("en-US", {
              weekday: "short",
              month: "short",
              day: "numeric",
              year: "numeric",
            })}
          </span>
          <div className="h-2 w-2 rounded-full bg-positive animate-pulse" title="System online" />
        </div>
      </div>
    </header>
  );
}

function NavDropdown({
  label,
  items,
  pathname,
}: {
  label: string;
  items: NavItem[];
  pathname: string;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const timeoutRef = useRef<ReturnType<typeof setTimeout>>(null);

  const isActive = items.some(
    (item) => pathname === item.href || pathname.startsWith(item.href + "/")
  );

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const handleMouseEnter = () => {
    if (timeoutRef.current) clearTimeout(timeoutRef.current);
    setOpen(true);
  };

  const handleMouseLeave = () => {
    timeoutRef.current = setTimeout(() => setOpen(false), 150);
  };

  return (
    <div
      ref={ref}
      className="relative"
      onMouseEnter={handleMouseEnter}
      onMouseLeave={handleMouseLeave}
    >
      <button
        onClick={() => setOpen(!open)}
        className={cn(
          "flex items-center gap-1 px-3 py-1.5 text-xs font-medium transition-colors rounded-sm",
          isActive
            ? "bg-primary/10 text-primary"
            : "text-muted-foreground hover:text-foreground hover:bg-muted/50"
        )}
      >
        {label}
        <ChevronDown
          className={cn(
            "h-3 w-3 transition-transform",
            open && "rotate-180"
          )}
        />
      </button>

      {open && (
        <div className="absolute left-0 top-full mt-0.5 z-50 min-w-[180px] rounded border border-border bg-card py-1 shadow-lg">
          {items.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className={cn(
                  "flex items-center gap-2.5 px-3 py-2 text-xs transition-colors",
                  active
                    ? "bg-primary/10 text-primary"
                    : "text-foreground/80 hover:bg-muted/50"
                )}
              >
                <Icon className="h-3.5 w-3.5" />
                {item.name}
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
