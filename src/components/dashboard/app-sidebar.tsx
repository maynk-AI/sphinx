
"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { signOut } from "next-auth/react";
import { useTheme } from "next-themes";
import { useEffect, useState } from "react";
import Image from "next/image";

import {
  LayoutDashboard,
  MessageSquareText,
  FolderGit2,
  History,
  PanelLeft,
  Sun,
  Moon,
  LogOut,
  CircleUserRound,
} from "lucide-react";

import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarTrigger,
} from "@/components/ui/sidebar";
import { BrandMark } from "@/components/brand-mark";

const navigation = [
  { label: "Dashboard", href: "/dashboard", icon: LayoutDashboard },
  { label: "Interviews", href: "/interviews/new", icon: MessageSquareText },
  { label: "Repositories", href: "/repositories", icon: FolderGit2 },
  { label: "History", href: "/interviews/history", icon: History },
];

export function AppSidebar({
  profile,
}: {
  profile: { name: string | null; email: string | null; image: string | null };
}) {
  const pathname = usePathname();
  const { resolvedTheme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  useEffect(() => { Promise.resolve().then(() => setMounted(true)); }, []);

  const isDark = resolvedTheme === "dark";

  return (
    <Sidebar
      collapsible="icon"
      className="border-r border-sidebar-border bg-sidebar text-sidebar-foreground"
      style={{ fontFamily: "var(--font-geist-sans)" }}
    >
      <SidebarHeader className="h-[68px] border-b border-sidebar-border bg-sidebar p-0">
        <div className="group/brand relative flex h-full items-center px-4">
          <div className="flex min-w-0 items-center gap-3 group-data-[collapsible=icon]:mx-auto">
            <div className="flex size-9 shrink-0 items-center justify-center rounded-xl border border-border bg-accent">
              <BrandMark className="size-7 object-contain" priority />
            </div>

            <span className="text-[15px] font-semibold tracking-[0.14em] text-sidebar-foreground group-data-[collapsible=icon]:hidden">
              SPHINX
            </span>
          </div>

          <SidebarTrigger
            aria-label="Toggle sidebar"
            className="ml-auto size-8 text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-accent-foreground group-data-[collapsible=icon]:absolute group-data-[collapsible=icon]:inset-0 group-data-[collapsible=icon]:m-auto group-data-[collapsible=icon]:size-9 group-data-[collapsible=icon]:opacity-0 group-data-[collapsible=icon]:hover:opacity-100 group-data-[collapsible=icon]:focus-visible:opacity-100"
          >
            <PanelLeft className="size-4" />
          </SidebarTrigger>
        </div>
      </SidebarHeader>

      <SidebarContent className="bg-sidebar px-3 pt-6">
        <SidebarGroup className="p-0">
          <div className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-[.16em] text-muted-foreground group-data-[collapsible=icon]:hidden">
            Workspace
          </div>

          <SidebarGroupContent>
            <SidebarMenu className="gap-1.5">
              {navigation.map((item) => {
                const Icon = item.icon;

                const active =
                  item.href === "/dashboard"
                    ? pathname === "/dashboard"
                    : pathname === item.href ||
                      pathname.startsWith(item.href + "/");

                return (
                  <SidebarMenuItem key={item.href}>
                    <SidebarMenuButton
                      asChild
                      isActive={active}
                      tooltip={item.label}
                      className={[
                        "relative h-10 rounded-lg px-3",
                        "text-[13px] font-medium",
                        "text-muted-foreground transition-colors",
                        "hover:bg-accent hover:text-foreground",
                        "data-[active=true]:bg-accent",
                        "data-[active=true]:text-foreground",
                        "group-data-[collapsible=icon]:justify-center",
                        "group-data-[collapsible=icon]:px-0",
                        "data-[active=true]:before:absolute",
                        "data-[active=true]:before:left-0",
                        "data-[active=true]:before:top-2.5",
                        "data-[active=true]:before:h-5",
                        "data-[active=true]:before:w-[2px]",
                        "data-[active=true]:before:rounded-full",
                        "data-[active=true]:before:bg-primary",
                      ].join(" ")}
                    >
                      <Link
                        href={item.href}
                        className="flex h-full w-full items-center gap-3"
                      >
                        <Icon
                          className={[
                            "size-[18px] shrink-0",
                            active ? "text-primary" : "text-muted-foreground",
                          ].join(" ")}
                          strokeWidth={1.8}
                        />
                        <span className="truncate group-data-[collapsible=icon]:hidden">
                          {item.label}
                        </span>
                      </Link>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                );
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarFooter className="gap-1 border-t border-sidebar-border bg-sidebar p-3">
        <SidebarMenu className="gap-1">
          <SidebarMenuItem>
            <SidebarMenuButton
              tooltip="Toggle theme"
              onClick={() => setTheme(isDark ? "light" : "dark")}
              className="h-10 rounded-lg px-3 text-[13px] text-muted-foreground hover:bg-accent hover:text-foreground group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0"
            >
              {mounted && isDark ? (
                <Sun className="size-[18px] shrink-0" />
              ) : (
                <Moon className="size-[18px] shrink-0" />
              )}
              <span className="group-data-[collapsible=icon]:hidden">
                Theme
              </span>
            </SidebarMenuButton>
          </SidebarMenuItem>

          <SidebarMenuItem>
            <SidebarMenuButton
              tooltip="Log out"
              onClick={() => signOut({ redirectTo: "/login" })}
              className="h-10 rounded-lg px-3 text-[13px] text-muted-foreground hover:bg-danger-surface hover:text-danger group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0"
            >
              <LogOut className="size-[18px] shrink-0" />
              <span className="group-data-[collapsible=icon]:hidden">
                Log out
              </span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
        <div className="mt-2 border-t border-sidebar-border pt-3">
          <div
            className="flex min-w-0 items-center gap-3 rounded-lg px-1 py-1 group-data-[collapsible=icon]:justify-center group-data-[collapsible=icon]:px-0"
            aria-label={[profile.name, profile.email].filter(Boolean).join(", ") || "GitHub account"}
            title={[profile.name, profile.email].filter(Boolean).join(" · ") || "GitHub account"}
          >
            {profile.image ? (
              <Image
                src={profile.image}
                alt=""
                width={36}
                height={36}
                unoptimized
                className="size-9 shrink-0 rounded-full border border-sidebar-border object-cover"
              />
            ) : (
              <div className="flex size-9 shrink-0 items-center justify-center rounded-full border border-sidebar-border bg-sidebar-accent text-sidebar-accent-foreground">
                <CircleUserRound className="size-[18px]" />
              </div>
            )}
            <div className="min-w-0 flex-1 group-data-[collapsible=icon]:hidden">
              <p className="truncate text-xs font-semibold text-sidebar-foreground">
                {profile.name || "GitHub account"}
              </p>
              <p className="mt-0.5 truncate text-[10px] text-muted-foreground">
                {profile.email || "Email unavailable"}
              </p>
            </div>
          </div>
        </div>
      </SidebarFooter>
    </Sidebar>
  );
}
