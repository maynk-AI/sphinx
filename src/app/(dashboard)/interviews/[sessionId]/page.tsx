"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  Check,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  FileCode2,
  LoaderCircle,
  MessageSquareText,
  Send,
  Sparkles,
} from "lucide-react";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import {
  errorMessage,
  frontendApi,
  type InterviewResult,
} from "@/lib/frontend-api";

export default function InterviewWorkspacePage() {
  const params = useParams<{ sessionId: string }>();
  const router = useRouter();
  const sessionId = params.sessionId;
  const [result, setResult] = useState<InterviewResult | null>(null);
  const [index, setIndex] = useState(0);
  const [answer, setAnswer] = useState("");
  const [loading, setLoading] = useState(true);
  const [working, setWorking] = useState(false);
  const [error, setError] = useState("");
  const loadSequence = useRef(0);
  const retryController = useRef<AbortController | null>(null);

  const load = useCallback(async () => {
    const sequence = ++loadSequence.current;
    setLoading(true);
    setError("");
    try {
      const data = await frontendApi<InterviewResult>(
        `/interviews/sessions/${sessionId}/results`,
      );
      if (sequence === loadSequence.current) setResult(data);
      return data;
    } catch (reason) {
      if (sequence === loadSequence.current) setError(errorMessage(reason));
    } finally {
      if (sequence === loadSequence.current) setLoading(false);
    }
  }, [sessionId]);
  useEffect(() => {
    void Promise.resolve().then(load);
  }, [load]);
  useEffect(() => () => retryController.current?.abort(), []);

  const questions = useMemo(() => result?.questions ?? [], [result]);
  const current = questions[index];
  const completed = questions.filter(
    (item) => item.evaluation?.status === "completed",
  ).length;
  const mainCount = questions.filter(
    (item) => !item.question.parent_question_id,
  ).length;
  const needsGeneration = !!result && result.session.status !== "completed" &&
    (result.session.status === "generation_failed" || mainCount < result.session.question_count);

  async function submitAnswer(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!current || (!current.answer && !answer.trim())) return;

    setWorking(true);
    setError("");

    try {
      let answerId = current.answer?.id;

      if (!answerId) {
        const saved = await frontendApi<{ id: string }>(
          `/interviews/questions/${current.question.id}/answers`,
          {
            method: "POST",
            body: JSON.stringify({ content: answer.trim() }),
          },
        );

        answerId = saved.id;
      }

      await frontendApi(`/interviews/answers/${answerId}/evaluate`, {
        method: "POST",
      });

      setAnswer("");
      await load();
    } catch (reason) {
      await load();
      setError(errorMessage(reason));
    } finally {
      setWorking(false);
    }
  }

  async function addFollowup() {
    if (!current) return;
    setWorking(true);
    setError("");
    try {
      await frontendApi(
        `/interviews/questions/${current.question.id}/follow-up`,
        { method: "POST" },
      );
      const data = await load();
      const next = data?.questions.findIndex(
        (item) => item.question.parent_question_id === current.question.id,
      ) ?? -1;
      if (next >= 0) setIndex(next);
    } catch (reason) {
      setError(errorMessage(reason));
    } finally {
      setWorking(false);
    }
  }

  async function finish() {
    setWorking(true);
    setError("");
    try {
      await frontendApi(`/interviews/sessions/${sessionId}/complete`, {
        method: "POST",
      });
      setWorking(false);
      router.push(`/interviews/${sessionId}/report`);
    } catch (reason) {
      setError(errorMessage(reason));
      setWorking(false);
    }
  }

  async function retryGeneration() {
    retryController.current?.abort();
    const controller = new AbortController();
    retryController.current = controller;
    setWorking(true);
    setError("");
    try {
      await frontendApi(`/interviews/sessions/${sessionId}/questions`, { method: "POST", signal: controller.signal });
      for (let attempt = 0; attempt < 120; attempt++) {
        const status = await frontendApi<{ status: "generating" | "ready" | "failed" }>(
          `/interviews/sessions/${sessionId}/questions`,
          { signal: controller.signal },
        );
        if (status.status === "ready") {
          await load();
          return;
        }
        if (status.status === "failed") throw new Error("We couldn’t finish generating your questions. Please try again.");
        await new Promise((resolve) => setTimeout(resolve, Math.min(2000 + attempt * 50, 5000)));
      }
      throw new Error("Question generation is still running. Try again in a moment to check its progress.");
    } catch (reason) {
      if (!controller.signal.aborted) setError(errorMessage(reason));
    } finally {
      retryController.current = null;
      setWorking(false);
    }
  }

  return (
    <div className="min-h-svh">
      <DashboardHeader />
      <main className="mx-auto w-full max-w-[1320px] px-4 py-5 sm:px-7 lg:px-9 lg:py-7">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <Link
            href="/interviews/history"
            className="inline-flex items-center gap-2 text-xs text-muted-foreground transition hover:text-foreground"
          >
            <ArrowLeft className="size-3.5" /> Leave session
          </Link>
          <div className="flex items-center gap-3 text-xs">
            <span className="text-muted-foreground">
              {completed} of {questions.length} evaluated
            </span>
            <div className="h-1.5 w-28 overflow-hidden rounded-full bg-muted">
              <div
                className="h-full rounded-full bg-primary transition-all"
                style={{
                  width: `${questions.length ? (completed / questions.length) * 100 : 0}%`,
                }}
              />
            </div>
          </div>
        </div>
        {loading ? (
          <div className="grid gap-5 lg:grid-cols-[230px_1fr]">
            <div className="h-56 animate-pulse rounded-xl bg-muted" />
            <div className="h-[480px] animate-pulse rounded-xl bg-muted" />
          </div>
        ) : !result || !current || needsGeneration ? (
          <div className="mx-auto mt-16 max-w-md rounded-xl border border-border bg-card p-8 text-center">
            {needsGeneration ? (
              <>
                <LoaderCircle className={`mx-auto size-7 text-muted-foreground ${working ? "animate-spin" : ""}`} />
                <h2 className="mt-4 font-semibold">Question generation needs another try</h2>
                <p className="mt-2 text-sm text-muted-foreground">Your session is saved. Retry to resume generating its remaining questions.</p>
                {error && <p role="alert" className="mt-3 text-xs text-danger-foreground">{error}</p>}
                <button disabled={working} onClick={retryGeneration} className="mt-5 rounded-lg bg-primary px-4 py-2.5 text-xs font-semibold text-primary-foreground disabled:opacity-50">
                  {working ? "Generating questions…" : "Retry question generation"}
                </button>
              </>
            ) : (
              <>
                <CircleHelp className="mx-auto size-7 text-muted-foreground" />
                <h2 className="mt-4 font-semibold">Interview unavailable</h2>
                <p className="mt-2 text-sm text-muted-foreground">{error || "This session has no questions to show."}</p>
                <Link href="/interviews/new" className="mt-5 inline-block text-sm font-semibold text-primary">Create an interview</Link>
              </>
            )}
          </div>
        ) : (
          <div className="grid gap-4 lg:grid-cols-[225px_minmax(0,1fr)]">
            <aside className="h-fit rounded-xl border border-border bg-card p-4">
              <p className="px-2 text-[10px] font-semibold uppercase tracking-[.14em] text-muted-foreground">
                SESSION GUIDE
              </p>
              <div className="mt-3 space-y-1">
                {questions.map((item, itemIndex) => (
                  <button
                    key={item.question.id}
                    onClick={() => {
                      setIndex(itemIndex);
                      setAnswer("");
                    }}
                    className={`flex w-full items-center gap-3 rounded-lg px-2.5 py-2.5 text-left transition ${itemIndex === index ? "bg-accent text-foreground" : "text-muted-foreground hover:bg-accent/60"}`}
                  >
                    <span
                      className={`flex size-6 shrink-0 items-center justify-center rounded-md text-[10px] font-semibold ${item.evaluation?.status === "completed" ? "bg-success-surface text-success-foreground" : itemIndex === index ? "bg-primary/15 text-primary" : "bg-muted"}`}
                    >
                      {item.evaluation?.status === "completed" ? (
                        <Check className="size-3.5" />
                      ) : (
                        itemIndex + 1
                      )}
                    </span>
                    <span className="min-w-0 flex-1 truncate text-xs">
                      {item.question.parent_question_id
                        ? `Follow-up ${itemIndex}`
                        : `Question ${item.question.position}`}
                    </span>
                    <span
                      className={`size-1.5 rounded-full ${item.evaluation?.status === "completed" ? "bg-success" : "bg-muted-foreground/40"}`}
                    />
                  </button>
                ))}
              </div>
              <div className="mt-4 border-t border-border pt-4">
                <button
                  disabled={
                    working ||
                    completed !== questions.length ||
                    questions.length === 0
                  }
                  onClick={finish}
                  className="h-9 w-full rounded-lg bg-primary text-xs font-semibold text-primary-foreground transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  {working ? "Working…" : "Complete interview"}
                </button>
                <p className="mt-2 text-center text-[10px] leading-4 text-muted-foreground">
                  Evaluate every question to complete.
                </p>
              </div>
            </aside>
            <section className="min-w-0 overflow-hidden rounded-xl border border-border bg-card">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-5 py-4 sm:px-7">
                <div className="flex items-center gap-2">
                  <span className="rounded-full border border-primary/20 bg-primary/[.07] px-2.5 py-1 text-[10px] font-semibold capitalize text-primary">
                    {current.question.difficulty} ·{" "}
                    {current.question.category.replaceAll("_", " ")}
                  </span>
                  {current.evaluation?.status === "completed" && (
                    <span className="inline-flex items-center gap-1 rounded-full border border-success-border bg-success-surface px-2.5 py-1 text-[10px] font-medium text-success-foreground">
                      <Check className="size-3" /> Reviewed
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-1">
                  <button
                    aria-label="Previous question"
                    disabled={index === 0}
                    onClick={() => {
                      setIndex((value) => Math.max(0, value - 1));
                      setAnswer("");
                    }}
                    className="flex size-8 items-center justify-center rounded-md text-muted-foreground hover:bg-accent disabled:opacity-30"
                  >
                    <ChevronLeft className="size-4" />
                  </button>
                  <span className="min-w-[48px] text-center text-[11px] text-muted-foreground">
                    {index + 1} / {questions.length}
                  </span>
                  <button
                    aria-label="Next question"
                    disabled={index >= questions.length - 1}
                    onClick={() => {
                      setIndex((value) =>
                        Math.min(questions.length - 1, value + 1),
                      );
                      setAnswer("");
                    }}
                    className="flex size-8 items-center justify-center rounded-md text-muted-foreground hover:bg-accent disabled:opacity-30"
                  >
                    <ChevronRight className="size-4" />
                  </button>
                </div>
              </div>
              <div className="mx-auto max-w-3xl px-5 py-7 sm:px-8 sm:py-9">
                <div className="mb-6 flex items-center gap-2 text-xs text-muted-foreground">
                  <MessageSquareText className="size-4 text-primary" />{" "}
                  Interview prompt
                </div>
                <h2 className="text-[21px] font-medium leading-[1.5] tracking-[-.02em] sm:text-[25px]">
                  {current.question.question}
                </h2>
                {!!current.question.related_files.length && (
                  <div className="mt-6">
                    <p className="mb-2 text-[10px] font-semibold uppercase tracking-[.13em] text-muted-foreground">
                      Relevant files
                    </p>
                    <div className="flex flex-wrap gap-2">
                      {current.question.related_files.map((file) => (
                        <span
                          key={file}
                          className="inline-flex max-w-full items-center gap-1.5 truncate rounded-md border border-border bg-background px-2.5 py-1.5 font-mono text-[10px] text-muted-foreground"
                        >
                          <FileCode2 className="size-3 shrink-0" />
                          {file}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {current.evaluation?.status === "completed" ? (
                  <div className="mt-8 space-y-4">
                    <div className="rounded-xl border border-border bg-background p-4 sm:p-5">
                      <div className="flex items-center justify-between">
                        <p className="text-xs font-semibold">Your response</p>
                        <span className="text-xs font-semibold text-primary">
                          Score {current.evaluation.score ?? "—"}
                        </span>
                      </div>
                      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-muted-foreground">
                        {current.answer?.content}
                      </p>
                    </div>

                    <div className="rounded-xl border border-border bg-background p-4 sm:p-5">
                      <div className="flex items-center gap-2 text-xs font-semibold">
                        <Sparkles className="size-4 text-primary" /> Feedback
                      </div>
                      <p className="mt-3 text-sm leading-6 text-muted-foreground">
                        {String(
                          current.evaluation.feedback?.summary ??
                            current.evaluation.feedback?.overall_feedback ??
                            "Your response has been evaluated. Review the criteria below for specific feedback.",
                        )}
                      </p>

                      {current.evaluation.criteria_results && (
                        <div className="mt-4 divide-y divide-border">
                          {current.evaluation.criteria_results.map(
                            (criterion) => (
                              <div key={criterion.criterion} className="py-3">
                                <div className="flex items-center justify-between gap-3">
                                  <span className="text-xs font-medium">
                                    {criterion.criterion}
                                  </span>
                                  <span
                                    className={`text-[10px] font-semibold uppercase ${criterion.level === "met" ? "text-success-foreground" : criterion.level === "partial" ? "text-warning-foreground" : "text-danger-foreground"}`}
                                  >
                                    {criterion.level}
                                  </span>
                                </div>
                                <p className="mt-1.5 text-xs leading-5 text-muted-foreground">
                                  {criterion.feedback}
                                </p>
                              </div>
                            ),
                          )}
                        </div>
                      )}
                    </div>

                    <button
                      onClick={addFollowup}
                      disabled={
                        working || !!current.question.parent_question_id ||
                        questions.some((item) => item.question.parent_question_id === current.question.id)
                      }
                      className="inline-flex h-9 items-center gap-2 rounded-lg border border-border px-3 text-xs font-medium hover:bg-accent disabled:opacity-40"
                    >
                      <Sparkles className="size-3.5" />
                      {working ? "Generating…" : "Ask a follow-up"}
                    </button>
                  </div>
                ) : current.answer ? (
                  <div className="mt-8 space-y-4">
                    <div className="rounded-xl border border-border bg-background p-4">
                      <p className="text-xs font-semibold">
                        Your saved response
                      </p>
                      <p className="mt-3 whitespace-pre-wrap text-sm leading-6 text-muted-foreground">
                        {current.answer.content}
                      </p>
                    </div>

                    <button
                      onClick={() =>
                        void submitAnswer({
                          preventDefault: () => {},
                        } as React.FormEvent<HTMLFormElement>)
                      }
                      disabled={working}
                      className="inline-flex h-10 items-center gap-2 rounded-lg bg-primary px-4 text-xs font-semibold text-primary-foreground disabled:opacity-50"
                    >
                      {working ? "Reviewing…" : "Retry evaluation"}
                    </button>
                  </div>
                ) : (
                  <form onSubmit={submitAnswer} className="mt-8">
                    <label
                      htmlFor="candidate-answer"
                      className="mb-2 block text-xs font-semibold"
                    >
                      Your answer
                    </label>
                    <textarea
                      id="candidate-answer"
                      value={answer}
                      onChange={(event) => setAnswer(event.target.value)}
                      maxLength={15000}
                      rows={8}
                      placeholder="Explain your thinking, tradeoffs, and the decisions you made…"
                      className="w-full resize-y rounded-xl border border-input bg-background px-4 py-3 text-sm leading-6 outline-none placeholder:text-muted-foreground/70 focus:border-primary focus:ring-2 focus:ring-primary/20"
                    />
                    <div className="mt-2 flex items-center justify-between">
                      <span className="text-[10px] text-muted-foreground">
                        {answer.length.toLocaleString()} / 15,000
                      </span>
                      <span className="text-[10px] text-muted-foreground">
                        Your answer is saved for this session.
                      </span>
                    </div>
                    <button
                      disabled={working || !answer.trim()}
                      className="mt-4 inline-flex h-10 items-center gap-2 rounded-lg bg-primary px-4 text-xs font-semibold text-primary-foreground transition hover:brightness-110 disabled:opacity-50"
                    >
                      {working ? (
                        <>
                          <LoaderCircle className="size-4 animate-spin" />
                          Reviewing…
                        </>
                      ) : (
                        <>
                          <Send className="size-3.5" />
                          Submit answer
                        </>
                      )}
                    </button>
                  </form>
                )}

                {error && (
                  <p
                    role="alert"
                    className="mt-5 rounded-lg border border-danger-border bg-danger-surface p-3 text-xs text-danger-foreground"
                  >
                    {error}
                  </p>
                )}
              </div>
            </section>
          </div>
        )}
      </main>
    </div>
  );
}
