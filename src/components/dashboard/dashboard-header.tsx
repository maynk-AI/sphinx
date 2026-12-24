"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Plus } from "lucide-react";

const pageTitles: Record<string, string> = {
  "/dashboard": "Overview",
  "/interviews/new": "New interview",
  "/repositories": "Repositories",
  "/interviews/history": "Interview history",
};

export function DashboardHeader() {
  const pathname = usePathname();
  const title = pageTitles[pathname] ?? (pathname.startsWith("/interviews/") ? "Interview workspace" : "SPHINX");

  return (
    <header className="sticky top-0 z-30 flex h-[66px] items-center justify-between border-b border-border bg-background/90 px-4 backdrop-blur-xl sm:px-7 lg:px-9">
      <div className="flex min-w-0 items-center">
        <h1 className="truncate text-[13px] font-medium text-foreground">{title}</h1>
      </div>
      <Link href="/interviews/new" className="inline-flex h-9 items-center gap-2 rounded-lg bg-primary px-3.5 text-xs font-semibold text-primary-foreground transition hover:brightness-110 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring">
        <Plus className="size-4" /> <span className="hidden sm:inline">New interview</span><span className="sm:hidden">New</span>
      </Link>
    </header>
  );
}
