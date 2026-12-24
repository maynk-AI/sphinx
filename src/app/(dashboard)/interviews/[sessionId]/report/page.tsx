"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CircleHelp,
  FileCode2,
  Sparkles,
  Target,
} from "lucide-react";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import {
  errorMessage,
  formatDate,
  frontendApi,
  type InterviewResult,
} from "@/lib/frontend-api";

export default function InterviewReportPage() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const [result, setResult] = useState<InterviewResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const loadSequence = useRef(0);
  useEffect(() => {
    const sequence = ++loadSequence.current;
    frontendApi<InterviewResult>(`/interviews/sessions/${sessionId}/results`)
      .then((data) => {
        if (sequence === loadSequence.current) {
          setResult(data);
          setError("");
        }
      })
      .catch((reason) => {
        if (sequence === loadSequence.current) setError(errorMessage(reason));
      })
      .finally(() => {
        if (sequence === loadSequence.current) setLoading(false);
      });
  }, [sessionId]);

  return (
    <div className="min-h-svh">
      <DashboardHeader />
      <main className="mx-auto w-full max-w-[1160px] px-5 py-8 sm:px-8 lg:px-10 lg:py-10">
        <Link
          href="/interviews/history"
          className="inline-flex items-center gap-2 text-xs text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-3.5" /> Interview history
        </Link>
        {loading || (!error && result?.session.id !== sessionId) ? (
          <div className="mt-6 h-80 animate-pulse rounded-xl bg-muted" />
        ) : error || !result ? (
          <div
            role="alert"
            className="mt-6 rounded-xl border border-danger-border bg-danger-surface p-5 text-sm text-danger-foreground"
          >
            {error || "Interview results unavailable."}
          </div>
        ) : (
          <>
            <header className="mt-6 flex flex-col justify-between gap-5 border-b border-border pb-7 sm:flex-row sm:items-end">
              <div>
                <p className="mb-2 text-[11px] font-semibold uppercase tracking-[.15em] text-primary">
                  SESSION REPORT
                </p>
                <h2 className="text-[30px] font-semibold tracking-[-.035em] sm:text-[36px]">
                  Interview results
                </h2>
                <p className="mt-2 text-sm text-muted-foreground">
                  {formatDate(result.session.started_at)} ·{" "}
                  {result.session.difficulty === "easy"
                    ? "Foundations"
                    : "Advanced"}{" "}
                  · {result.questions.length} questions
                </p>
              </div>
              <Link
                href={`/interviews/${sessionId}`}
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-border px-4 text-xs font-semibold transition hover:bg-accent"
              >
                Review session <ArrowRight className="size-3.5" />
              </Link>
            </header>
            <section className="mt-6 grid gap-3 sm:grid-cols-3">
              <div className="rounded-xl border border-border bg-card p-5">
                <p className="text-xs text-muted-foreground">Overall score</p>
                <p className="mt-3 text-3xl font-semibold">
                  {result.session.overall_score === null
                    ? "—"
                    : `${result.session.overall_score}%`}
                </p>
                <p className="mt-1 text-[10px] text-muted-foreground">
                  Calculated from completed question evaluations
                </p>
              </div>
              <div className="rounded-xl border border-border bg-card p-5">
                <p className="text-xs text-muted-foreground">
                  Questions reviewed
                </p>
                <p className="mt-3 text-3xl font-semibold">
                  {
                    result.questions.filter(
                      (question) => question.evaluation?.status === "completed",
                    ).length
                  }
                  <span className="text-lg text-muted-foreground">
                    {" "}
                    / {result.questions.length}
                  </span>
                </p>
                <p className="mt-1 text-[10px] text-muted-foreground">
                  Interview prompts with feedback
                </p>
              </div>
              <div className="rounded-xl border border-border bg-card p-5">
                <p className="text-xs text-muted-foreground">Session status</p>
                <p className="mt-3 text-2xl font-semibold capitalize">
                  {result.session.status}
                </p>
                <p className="mt-1 text-[10px] text-muted-foreground">
                  {result.session.completed_at
                    ? `Completed ${formatDate(result.session.completed_at)}`
                    : "This session is still open"}
                </p>
              </div>
            </section>
            <div className="mb-4 mt-9 flex items-end justify-between">
              <div>
                <h3 className="text-base font-semibold">Question breakdown</h3>
                <p className="mt-1 text-xs text-muted-foreground">
                  Your responses and evaluation notes
                </p>
              </div>
              <Target className="size-4 text-muted-foreground" />
            </div>
            <div className="space-y-3">
              {result.questions.map(
                ({ question, answer, evaluation }, index) => (
                  <article
                    key={question.id}
                    className="overflow-hidden rounded-xl border border-border bg-card"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <span className="flex size-7 items-center justify-center rounded-md bg-accent text-[11px] font-semibold text-primary">
                          {index + 1}
                        </span>
                        <span className="text-xs font-semibold capitalize">
                          {question.category.replaceAll("_", " ")}
                        </span>
                        <span className="text-[10px] capitalize text-muted-foreground">
                          {question.difficulty}
                        </span>
                      </div>
                      {evaluation?.status === "completed" ? (
                        <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-success-foreground">
                          <Check className="size-3.5" /> Score{" "}
                          {evaluation.score ?? "—"}
                        </span>
                      ) : (
                        <span className="text-[10px] capitalize text-muted-foreground">
                          {evaluation?.status || "Not answered"}
                        </span>
                      )}
                    </div>
                    <div className="px-5 py-5">
                      <p className="text-sm leading-6">{question.question}</p>
                      {question.related_files.length > 0 && (
                        <div className="mt-3 flex flex-wrap gap-2">
                          {question.related_files.map((file) => (
                            <span
                              key={file}
                              className="inline-flex items-center gap-1 rounded-md border border-border px-2 py-1 font-mono text-[9px] text-muted-foreground"
                            >
                              <FileCode2 className="size-3" />
                              {file}
                            </span>
                          ))}
                        </div>
                      )}
                      {answer && (
                        <div className="mt-5 rounded-lg bg-background p-4">
                          <p className="text-[10px] font-semibold uppercase tracking-[.1em] text-muted-foreground">
                            Your answer
                          </p>
                          <p className="mt-2 whitespace-pre-wrap text-xs leading-5 text-muted-foreground">
                            {answer.content}
                          </p>
                        </div>
                      )}
                      {evaluation?.feedback && (
                        <div className="mt-4 flex gap-3 rounded-lg border border-primary/15 bg-primary/[.04] p-4">
                          <Sparkles className="mt-0.5 size-4 shrink-0 text-primary" />
                          <div>
                            <p className="text-[11px] font-semibold">
                              Feedback
                            </p>
                            <p className="mt-1 text-xs leading-5 text-muted-foreground">
                              {String(
                                evaluation.feedback.summary ??
                                  evaluation.feedback.overall_feedback ??
                                  "Evaluation feedback is available in the criteria below.",
                              )}
                            </p>
                          </div>
                        </div>
                      )}
                      {evaluation?.criteria_results && (
                        <div className="mt-4 grid gap-2 sm:grid-cols-2">
                          {evaluation.criteria_results.map((criterion) => (
                            <div
                              key={criterion.criterion}
                              className="rounded-lg border border-border bg-background p-3"
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="text-[11px] font-medium">
                                  {criterion.criterion}
                                </span>
                                <span
                                  className={`text-[9px] font-semibold uppercase ${criterion.level === "met" ? "text-success-foreground" : criterion.level === "partial" ? "text-warning-foreground" : "text-danger-foreground"}`}
                                >
                                  {criterion.level}
                                </span>
                              </div>
                              <p className="mt-2 text-[10px] leading-4 text-muted-foreground">
                                {criterion.feedback}
                              </p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </article>
                ),
              )}
            </div>
          </>
        )}
        {!loading && error && (
          <div className="mt-6 flex items-center gap-2 text-xs text-muted-foreground">
            <CircleHelp className="size-4" /> Check that this session belongs to
            your account and try again.
          </div>
        )}
      </main>
    </div>
  );
}
