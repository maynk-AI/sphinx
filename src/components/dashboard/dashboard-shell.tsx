
"use client";

import type { ReactNode } from "react";
import {
  SidebarInset,
  SidebarProvider,
} from "@/components/ui/sidebar";
import { AppSidebar } from "./app-sidebar";
import { SidebarTrigger } from "@/components/ui/sidebar";

type DashboardProfile = { name: string | null; email: string | null; image: string | null };

export function DashboardShell({ children, profile }: { children: ReactNode; profile: DashboardProfile }) {
  return (
    <SidebarProvider
      defaultOpen
      style={
        {
          "--sidebar-width": "250px",
          "--sidebar-width-icon": "68px",
          "--sidebar-width-mobile": "280px",
        } as React.CSSProperties
      }
    >
      <div className="flex min-h-svh w-full bg-background text-foreground">
        <AppSidebar profile={profile} />
        <SidebarInset className="min-w-0 bg-background">
          <div className="fixed bottom-4 left-4 z-40 md:hidden">
            <SidebarTrigger aria-label="Open navigation" className="size-10 rounded-full border border-border bg-card text-foreground shadow-lg shadow-black/10 hover:bg-accent" />
          </div>
          {children}
        </SidebarInset>
      </div>
    </SidebarProvider>
  );
}
