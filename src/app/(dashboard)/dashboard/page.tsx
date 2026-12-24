"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  Clock3,
  Code2,
  FolderGit2,
  GitBranch,
  MessageSquareText,
  Plus,
  Sparkles,
} from "lucide-react";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import {
  errorMessage,
  formatDate,
  frontendApi,
  type InterviewSession,
} from "@/lib/frontend-api";

export default function DashboardPage() {
  const [sessions, setSessions] = useState<InterviewSession[]>([]);
  const [repositoryCount, setRepositoryCount] = useState<number | null>(null);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.allSettled([
      frontendApi<{ sessions: InterviewSession[] }>("/interviews/history"),
      frontendApi<{ repositories: unknown[] }>("/users/github-repositories"),
    ])
      .then(([history, repos]) => {
        if (history.status === "fulfilled") setSessions(history.value.sessions);
        else setError(errorMessage(history.reason));
        setRepositoryCount(
          repos.status === "fulfilled" ? repos.value.repositories.length : null,
        );
      })
      .finally(() => setBusy(false));
  }, []);

  const completed = sessions.filter(
    (session) => session.status === "completed",
  );
  const scores = completed
    .map((session) => session.overall_score)
    .filter((score): score is number => score !== null);
  const average = scores.length
    ? `${Math.round(scores.reduce((sum, score) => sum + score, 0) / scores.length)}%`
    : "—";
  const stats = [
    {
      label: "Sessions completed",
      value: busy ? "…" : String(completed.length),
      icon: MessageSquareText,
    },
    {
      label: "Questions practised",
      value: busy
        ? "…"
        : String(completed.reduce((sum, item) => sum + item.question_count, 0)),
      icon: Code2,
    },
    { label: "Average score", value: busy ? "…" : average, icon: Sparkles },
  ];

  return (
    <div className="min-h-svh">
      <DashboardHeader />
      <main className="mx-auto w-full max-w-[1360px] space-y-8 px-5 py-8 sm:px-8 lg:px-10 lg:py-10">
        <section className="relative overflow-hidden rounded-2xl border border-border bg-card p-6 sm:p-9 lg:p-11">
          <div
            className="pointer-events-none absolute right-0 top-0 h-full w-[42%] opacity-70"
            style={{
              background:
                "radial-gradient(ellipse at 70% 30%, rgba(124,91,210,.14), transparent 62%)",
            }}
          />
          <div className="relative max-w-2xl">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/[.08] px-3 py-1.5 text-[11px] font-medium tracking-wide text-primary">
              <Sparkles className="size-3.5" /> YOUR PRACTICE, GROUNDED IN YOUR
              CODE
            </div>
            <h2 className="text-[32px] font-semibold leading-[1.13] tracking-[-.045em] sm:text-[42px]">
              Know your code.
              <br />
              <span className="text-muted-foreground">Own your decisions.</span>
            </h2>
            <p className="mt-4 max-w-lg text-[14px] leading-6 text-muted-foreground sm:text-[15px]">
              Build confidence explaining the systems you’ve built, one
              thoughtful interview at a time.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                href="/interviews/new"
                className="inline-flex h-11 items-center gap-2 rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground transition hover:brightness-110"
              >
                <Plus className="size-4" /> Start an interview{" "}
                <ArrowUpRight className="size-4" />
              </Link>
              <Link
                href="/repositories"
                className="inline-flex h-11 items-center gap-2 rounded-lg border border-border bg-background/60 px-4 text-sm font-medium text-foreground transition hover:bg-accent"
              >
                <FolderGit2 className="size-4 text-muted-foreground" /> Your
                repositories
              </Link>
            </div>
          </div>
        </section>

        {error && (
          <div
            role="alert"
            className="rounded-xl border border-danger-border bg-danger-surface px-4 py-3 text-sm text-danger-foreground"
          >
            Couldn’t load your overview: {error}
          </div>
        )}

        <section className="grid gap-3 sm:grid-cols-3">
          {stats.map(({ label, value, icon: Icon }) => (
            <article
              key={label}
              className="rounded-xl border border-border bg-card px-5 py-5"
            >
              <div className="flex items-center justify-between">
                <p className="text-[13px] text-muted-foreground">{label}</p>
                <Icon className="size-[17px] text-primary/80" />
              </div>
              <p className="mt-5 text-[30px] font-semibold tracking-tight">
                {value}
              </p>
            </article>
          ))}
        </section>

        <section className="grid gap-4 xl:grid-cols-[1.45fr_1fr]">
          <article className="overflow-hidden rounded-xl border border-border bg-card">
            <div className="flex items-center justify-between border-b border-border px-5 py-4 sm:px-6">
              <div>
                <h3 className="text-sm font-semibold">Recent interviews</h3>
                <p className="mt-1 text-xs text-muted-foreground">
                  Pick up where your practice left off
                </p>
              </div>
              <Link
                href="/interviews/history"
                className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:text-primary/80"
              >
                Full history <ArrowRight className="size-3.5" />
              </Link>
            </div>
            {busy ? (
              <div className="space-y-3 p-5">
                {[0, 1, 2].map((i) => (
                  <div
                    key={i}
                    className="h-12 animate-pulse rounded-lg bg-muted"
                  />
                ))}
              </div>
            ) : sessions.length ? (
              <div className="divide-y divide-border">
                {sessions.slice(0, 4).map((session) => (
                  <Link
                    href={session.status === "completed" ? `/interviews/${session.id}/report` : `/interviews/${session.id}`}
                    key={session.id}
                    className="flex items-center gap-4 px-5 py-4 transition hover:bg-accent/50 sm:px-6"
                  >
                    <div className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-primary">
                      <Code2 className="size-4" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[13px] font-medium">
                        Interview session
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {formatDate(session.started_at)} · {session.difficulty}{" "}
                        · {session.question_count} questions
                      </p>
                    </div>
                    <span className="rounded-full border border-border px-2.5 py-1 text-[10px] capitalize text-muted-foreground">
                      {session.status}
                    </span>
                    <ArrowRight className="hidden size-4 text-muted-foreground sm:block" />
                  </Link>
                ))}
              </div>
            ) : (
              <div className="flex min-h-48 flex-col items-center justify-center px-6 py-10 text-center">
                <div className="flex size-11 items-center justify-center rounded-xl border border-border bg-background text-muted-foreground">
                  <Clock3 className="size-5" />
                </div>
                <p className="mt-4 text-sm font-medium">
                  Your practice starts here
                </p>
                <p className="mt-1 max-w-xs text-xs leading-5 text-muted-foreground">
                  Your interview sessions and results will appear here.
                </p>
                <Link
                  href="/interviews/new"
                  className="mt-4 text-xs font-semibold text-primary hover:underline"
                >
                  Start your first interview{" "}
                  <ArrowRight className="ml-1 inline size-3.5" />
                </Link>
              </div>
            )}
          </article>
          <article className="rounded-xl border border-border bg-card">
            <div className="border-b border-border px-5 py-4 sm:px-6">
              <h3 className="text-sm font-semibold">
                Code, in the conversation
              </h3>
              <p className="mt-1 text-xs text-muted-foreground">
                Your connected GitHub workspace
              </p>
            </div>
            <div className="p-5 sm:p-6">
              <div className="flex items-start gap-3">
                <div className="flex size-10 shrink-0 items-center justify-center rounded-xl border border-border bg-background text-primary">
                  <GitBranch className="size-[18px]" />
                </div>
                <div>
                  <p className="text-sm font-medium">
                    {repositoryCount === null
                      ? busy ? "Checking GitHub connection" : "Couldn’t check GitHub connection"
                      : repositoryCount
                        ? `${repositoryCount} repositories available`
                        : "No repositories available"}
                  </p>
                  <p className="mt-1 text-xs leading-5 text-muted-foreground">
                    Choose a codebase and practise questions grounded in the
                    work you’ve done.
                  </p>
                </div>
              </div>
              <Link
                href="/repositories"
                className="mt-6 flex h-10 w-full items-center justify-center gap-2 rounded-lg border border-border text-xs font-semibold transition hover:bg-accent"
              >
                <FolderGit2 className="size-3.5" /> Manage repositories{" "}
                <ArrowRight className="size-3.5" />
              </Link>
              {(repositoryCount === 0 || repositoryCount === null) && (
                <a
                  href="/github/install"
                  className="mt-3 block text-center text-xs text-primary hover:underline"
                >
                  Connect GitHub account
                </a>
              )}
            </div>
          </article>
        </section>
      </main>
    </div>
  );
}
