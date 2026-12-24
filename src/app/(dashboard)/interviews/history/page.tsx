"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  CalendarDays,
  CircleCheck,
  Clock3,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import {
  errorMessage,
  formatDate,
  frontendApi,
  type InterviewSession,
} from "@/lib/frontend-api";

export default function InterviewHistoryPage() {
  const [sessions, setSessions] = useState<InterviewSession[]>([]);
  const [filter, setFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  useEffect(() => {
    frontendApi<{ sessions: InterviewSession[] }>("/interviews/history")
      .then((data) => setSessions(data.sessions))
      .catch((reason) => setError(errorMessage(reason)))
      .finally(() => setLoading(false));
  }, []);
  const visible = useMemo(
    () =>
      sessions.filter(
        (session) =>
          (filter === "all" || session.status === filter) &&
          `${session.difficulty} ${session.status}`
            .toLowerCase()
            .includes(query.toLowerCase()),
      ),
    [sessions, filter, query],
  );

  return (
    <div className="min-h-svh">
      <DashboardHeader />
      <main className="mx-auto w-full max-w-[1280px] px-5 py-8 sm:px-8 lg:px-10 lg:py-10">
        <div className="mb-7">
          <p className="mb-2 text-[11px] font-semibold uppercase tracking-[.15em] text-primary">
            YOUR PRACTICE
          </p>
          <h2 className="text-[30px] font-semibold tracking-[-.035em] sm:text-[36px]">
            Interview history
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Review completed sessions and continue building your confidence.
          </p>
        </div>
        <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 sm:max-w-sm">
            <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search by level or status"
              className="h-9 w-full rounded-lg border border-input bg-background pl-9 pr-3 text-xs outline-none placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/20"
            />
          </div>
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="ml-1 size-3.5 text-muted-foreground" />
            {["all", "completed", "active"].map((item) => (
              <button
                key={item}
                onClick={() => setFilter(item)}
                className={`h-8 rounded-md px-3 text-[11px] font-medium capitalize transition ${filter === item ? "bg-accent text-foreground" : "text-muted-foreground hover:bg-accent/60"}`}
              >
                {item === "all" ? "All sessions" : item}
              </button>
            ))}
          </div>
        </div>
        {error && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-danger-border bg-danger-surface p-4 text-sm text-danger-foreground"
          >
            {error}
          </div>
        )}
        <section className="mt-4 overflow-hidden rounded-xl border border-border bg-card">
          <div className="hidden grid-cols-[1.5fr_1fr_100px_100px_40px] items-center border-b border-border px-5 py-3 text-[10px] font-semibold uppercase tracking-[.12em] text-muted-foreground sm:grid">
            <span>Session</span>
            <span>Started</span>
            <span>Questions</span>
            <span>Score</span>
            <span />
          </div>
          {loading ? (
            <div className="space-y-2 p-4">
              {[1, 2, 3].map((i) => (
                <div
                  key={i}
                  className="h-16 animate-pulse rounded-lg bg-muted"
                />
              ))}
            </div>
          ) : !error && visible.length ? (
            <div className="divide-y divide-border">
              {visible.map((session) => (
                <Link
                  key={session.id}
                  href={session.status === "completed" ? `/interviews/${session.id}/report` : `/interviews/${session.id}`}
                  className="grid gap-3 px-4 py-4 transition hover:bg-accent/40 sm:grid-cols-[1.5fr_1fr_100px_100px_40px] sm:items-center sm:px-5"
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={`flex size-9 shrink-0 items-center justify-center rounded-lg ${session.status === "completed" ? "bg-success-surface text-success-foreground" : "bg-primary/10 text-primary"}`}
                    >
                      {session.status === "completed" ? (
                        <CircleCheck className="size-4" />
                      ) : (
                        <Clock3 className="size-4" />
                      )}
                    </div>
                    <div>
                      <p className="text-xs font-semibold">
                        {session.difficulty === "easy"
                          ? "Foundations"
                          : "Advanced"}{" "}
                        interview
                      </p>
                      <p className="mt-1 text-[10px] capitalize text-muted-foreground">
                        {session.status}
                      </p>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-2 text-[11px] text-muted-foreground">
                    <CalendarDays className="size-3.5" />
                    {formatDate(session.started_at)}
                  </span>
                  <span className="text-[11px] text-muted-foreground">
                    {session.question_count} questions
                  </span>
                  <span className="text-[11px] font-medium">
                    {session.overall_score === null
                      ? "—"
                      : `${Math.round(session.overall_score)}%`}
                  </span>
                  <ArrowRight className="hidden size-4 text-muted-foreground sm:block" />
                </Link>
              ))}
            </div>
          ) : (
            !error && (
              <div className="flex min-h-60 flex-col items-center justify-center px-6 py-12 text-center">
                <div className="flex size-11 items-center justify-center rounded-xl border border-border bg-background text-muted-foreground">
                  <Clock3 className="size-5" />
                </div>
                <p className="mt-4 text-sm font-medium">
                  {sessions.length
                    ? "No sessions match these filters"
                    : "No interviews yet"}
                </p>
                <p className="mt-1 max-w-sm text-xs leading-5 text-muted-foreground">
                  {sessions.length
                    ? "Adjust your search or choose another status."
                    : "Your completed sessions and feedback will be gathered here."}
                </p>
                {!sessions.length && (
                  <Link
                    href="/interviews/new"
                    className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-primary"
                  >
                    Start an interview <ArrowRight className="size-3.5" />
                  </Link>
                )}
              </div>
            )
          )}
        </section>
      </main>
    </div>
  );
}
