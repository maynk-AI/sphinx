import type { ReactNode } from "react";
import { Suspense } from "react";
import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { auth } from "@/lib/auth";
import { syncCurrentUser } from "@/lib/user-sync";
import { redirect } from "next/navigation";
import { connection } from "next/server";
import Link from "next/link";

async function AuthenticatedDashboard({ children }: { children: ReactNode }) {
  await connection();
  const session = await auth();
  if (!session?.user?.id) redirect("/login");
  try {
    await syncCurrentUser();
  } catch (error) {
    console.error("Account synchronization failed", error);
    return (
      <DashboardShell
        profile={{
          name: session.user.name ?? null,
          email: session.user.email ?? null,
          image: session.user.image ?? null,
        }}
      >
        <main className="mx-auto flex min-h-svh w-full max-w-3xl items-center px-5 py-12 sm:px-8">
          <section
            role="alert"
            className="w-full rounded-2xl border border-border bg-card p-6 sm:p-8"
          >
            <p className="text-[11px] font-semibold uppercase tracking-[.15em] text-primary">
              SERVICE CONNECTION
            </p>
            <h1 className="mt-3 text-2xl font-semibold tracking-tight">
              SPHINX is temporarily unavailable
            </h1>
            <p className="mt-2 text-sm leading-6 text-muted-foreground">
              Your sign-in is active, but SPHINX could not finish syncing your
              account right now. Your sign-in is still active. Please try again
              in a moment.
            </p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link
                href="/dashboard"
                className="inline-flex h-10 items-center rounded-lg bg-primary px-4 text-xs font-semibold text-primary-foreground"
              >
                Retry connection
              </Link>
            </div>
          </section>
        </main>
      </DashboardShell>
    );
  }
  return (
    <DashboardShell
      profile={{
        name: session.user.name ?? null,
        email: session.user.email ?? null,
        image: session.user.image ?? null,
      }}
    >
      {children}
    </DashboardShell>
  );
}

export default function DashboardLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense fallback={<div className="min-h-svh bg-background" />}>
      <AuthenticatedDashboard>{children}</AuthenticatedDashboard>
    </Suspense>
  );
}
