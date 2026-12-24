"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  Check,
  FolderGit2,
  LoaderCircle,
  MessageSquareText,
  Sparkles,
} from "lucide-react";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import { errorMessage, frontendApi } from "@/lib/frontend-api";

type Repo = {
  id: string;
  name: string;
  full_name: string;
  default_branch: string;
  private: boolean;
  description: string | null;
  language?: string | null;
};
const counts = [3, 5, 8, 10];

export default function NewInterviewPage() {
  const router = useRouter();
  const [repos, setRepos] = useState<Repo[]>([]);
  const [repositoryId, setRepositoryId] = useState("");
  const [difficulty, setDifficulty] = useState<"easy" | "hard">("easy");
  const [questionCount, setQuestionCount] = useState(5);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [startStage, setStartStage] = useState("");
  const [pendingSessionId, setPendingSessionId] = useState<string | null>(null);
  const [error, setError] = useState("");
  const workflowController = useRef<AbortController | null>(null);
  useEffect(() => {
    frontendApi<{ repositories: Array<Omit<Repo, "id"> & { id: number }> }>(
      "/users/github-repositories",
    )
      .then(({ repositories }) => {
        const normalizedRepositories = repositories.map((repo) => ({
          ...repo,
          id: String(repo.id),
        }));
        setRepos(normalizedRepositories);
        if (normalizedRepositories[0]) {
          setRepositoryId(normalizedRepositories[0].id);
        }
      })
      .catch((reason) => setError(errorMessage(reason)))
      .finally(() => setLoading(false));
  }, []);
  useEffect(() => () => workflowController.current?.abort(), []);

  async function startInterview(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!repositoryId) return;
    workflowController.current?.abort();
    const controller = new AbortController();
    workflowController.current = controller;
    setStarting(true);
    setStartStage("Preparing repository…");
    setError("");
    try {
      let sessionId = pendingSessionId;
      if (!sessionId) {
        const selectedRepository = repos.find(
          (repo) => String(repo.id) === repositoryId,
        );
        if (!selectedRepository) throw new Error("Choose a repository to continue.");
        const synced = await frontendApi<{ repository_id: string }>("/repositories/sync", {
          method: "POST",
          signal: controller.signal,
          body: JSON.stringify({
            github_repo_id: Number(selectedRepository.id),
            name: selectedRepository.full_name.split("/").at(-1) ?? selectedRepository.full_name,
            full_name: selectedRepository.full_name,
            owner: selectedRepository.full_name.split("/")[0],
            default_branch: selectedRepository.default_branch,
            is_private: selectedRepository.private,
            html_url: `https://github.com/${selectedRepository.full_name}`,
            description: selectedRepository.description,
          }),
        });
        let syncStatus: "pending" | "processing" | "completed" | "failed" | null = null;
        for (let attempt = 0; attempt < 120; attempt++) {
          setStartStage(syncStatus === "processing" ? "Indexing source files…" : "Waiting for synchronization to start…");
          const status = await frontendApi<{ sync_status: "pending" | "processing" | "completed" | "failed" }>(`/repositories/${synced.repository_id}/sync-status`, { signal: controller.signal });
          syncStatus = status.sync_status;
          if (syncStatus === "completed" || syncStatus === "failed") break;
          await new Promise((resolve) => setTimeout(resolve, Math.min(2000 + attempt * 50, 5000)));
        }
        if (syncStatus === "failed") throw new Error("Repository synchronization didn’t finish. Please try again from Repositories.");
        if (syncStatus !== "completed") throw new Error("Repository indexing is taking longer than expected. Check its status on the Repositories page before trying again.");
        setStartStage("Creating your interview…");
        const session = await frontendApi<{ id: string }>("/interviews/sessions", {
          method: "POST",
          signal: controller.signal,
          body: JSON.stringify({ repository_id: synced.repository_id, difficulty, question_count: questionCount }),
        });
        sessionId = session.id;
        setPendingSessionId(session.id);
      }
      setStartStage("Generating your questions…");
      await frontendApi(`/interviews/sessions/${sessionId}/questions`, {
        method: "POST",
        signal: controller.signal,
      });
      for (let attempt = 0; attempt < 120; attempt++) {
        const status = await frontendApi<{ status: "generating" | "ready" | "failed" }>(`/interviews/sessions/${sessionId}/questions`, { signal: controller.signal });
        if (status.status === "ready") {
          setStarting(false);
          setStartStage("");
          setPendingSessionId(null);
          router.push(`/interviews/${sessionId}`);
          return;
        }
        if (status.status === "failed") throw new Error("We couldn’t finish generating your questions. Try again to resume.");
        await new Promise((resolve) => setTimeout(resolve, Math.min(2000 + attempt * 50, 5000)));
      }
      throw new Error("Question generation is still running. Try again in a moment to check its progress.");
    } catch (reason) {
      setStarting(false);
      setStartStage("");
      if (!controller.signal.aborted) {
        setError(errorMessage(reason));
      }
    }
  }

  return (
    <div className="min-h-svh">
      <DashboardHeader />
      <main className="mx-auto w-full max-w-[1160px] px-5 py-8 sm:px-8 lg:px-10 lg:py-10">
        <div className="mb-8">
          <p className="mb-2 text-[11px] font-semibold uppercase tracking-[.15em] text-primary">
            PRACTICE SETUP
          </p>
          <h2 className="text-[30px] font-semibold tracking-[-.035em] sm:text-[36px]">
            Build your interview
          </h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Choose a codebase and a pace that fits your practice.
          </p>
        </div>
        <form
          onSubmit={startInterview}
          className="grid min-w-0 gap-5 lg:grid-cols-[minmax(0,1fr)_340px]"
        >
          <div className="min-w-0 space-y-5">
            <section className="rounded-xl border border-border bg-card p-5 sm:p-6">
              <div className="mb-5 flex items-center gap-3">
                <div className="flex size-9 items-center justify-center rounded-lg bg-primary/[.1] text-primary">
                  <FolderGit2 className="size-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold">
                    Choose your repository
                  </h3>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Questions will use the project’s code as context.
                  </p>
                </div>
              </div>
              {loading ? (
                <div className="h-16 animate-pulse rounded-lg bg-muted" />
              ) : repos.length ? (
                <div className="grid min-w-0 gap-2">
                  {repos.map((repo) => (
                    <button
                      type="button"
                      disabled={starting || Boolean(pendingSessionId)}
                      onClick={() => setRepositoryId(repo.id)}
                      key={repo.id}
                      title={repo.description || undefined}
                      className={`flex w-full min-w-0 max-w-full items-center gap-3 overflow-hidden rounded-lg border p-3.5 text-left transition ${repositoryId === repo.id ? "border-primary/50 bg-primary/[.07]" : "border-border hover:bg-accent/60"}`}
                    >
                      <div className="flex size-8 shrink-0 items-center justify-center rounded-md bg-background text-muted-foreground">
                        <FolderGit2 className="size-4" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-xs font-semibold">
                          {repo.full_name}
                        </p>
                        <p className="mt-1 w-full min-w-0 max-w-full line-clamp-2 break-words text-[11px] text-muted-foreground [overflow-wrap:anywhere]">
                          {repo.description || repo.language || "Repository"}
                        </p>
                      </div>
                      {repositoryId === repo.id && (
                        <Check className="size-4 text-primary" />
                      )}
                    </button>
                  ))}
                </div>
              ) : (
                <div className="rounded-lg border border-dashed border-border p-6 text-center">
                  <p className="text-sm font-medium">
                    No GitHub repositories connected
                  </p>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Connect and sync a repository before creating an interview.
                  </p>
                  <a
                    href="/repositories"
                    className="mt-4 inline-block text-xs font-semibold text-primary"
                  >
                    Go to repositories →
                  </a>
                </div>
              )}
            </section>
            <section className="rounded-xl border border-border bg-card p-5 sm:p-6">
              <div className="mb-5 flex items-center gap-3">
                <div className="flex size-9 items-center justify-center rounded-lg bg-primary/[.1] text-primary">
                  <Sparkles className="size-4" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold">Set the challenge</h3>
                  <p className="mt-1 text-xs text-muted-foreground">
                    You can build up to harder questions as you improve.
                  </p>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-2">
                {(["easy", "hard"] as const).map((item) => (
                  <button
                    type="button"
                    disabled={starting || Boolean(pendingSessionId)}
                    key={item}
                    onClick={() => setDifficulty(item)}
                    className={`rounded-lg border p-3.5 text-left transition ${difficulty === item ? "border-primary/50 bg-primary/[.07]" : "border-border hover:bg-accent/60"}`}
                  >
                    <p className="text-xs font-semibold capitalize">
                      {item === "easy" ? "Foundations" : "Advanced"}
                    </p>
                    <p className="mt-1 text-[11px] text-muted-foreground">
                      {item === "easy"
                        ? "Build fluency and explain core ideas"
                        : "Explore tradeoffs and deeper reasoning"}
                    </p>
                  </button>
                ))}
              </div>
            </section>
          </div>
          <aside className="h-fit min-w-0 rounded-xl border border-border bg-card p-5 sm:p-6">
            <div className="flex items-center gap-3">
              <div className="flex size-9 items-center justify-center rounded-lg bg-primary/[.1] text-primary">
                <MessageSquareText className="size-4" />
              </div>
              <div>
                <h3 className="text-sm font-semibold">Session length</h3>
                <p className="mt-1 text-xs text-muted-foreground">
                  Choose how many prompts to work through.
                </p>
              </div>
            </div>
            <div className="mt-5 grid grid-cols-4 gap-2">
              {counts.map((count) => (
                <button
                  type="button"
                  disabled={starting || Boolean(pendingSessionId)}
                  key={count}
                  onClick={() => setQuestionCount(count)}
                  className={`h-10 rounded-lg border text-xs font-semibold transition ${questionCount === count ? "border-primary/50 bg-primary/[.1] text-primary" : "border-border text-muted-foreground hover:bg-accent"}`}
                >
                  {count}
                </button>
              ))}
            </div>
            <div className="my-5 h-px bg-border" />
            <div className="space-y-3 text-xs">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Level</span>
                <span className="capitalize">
                  {difficulty === "easy" ? "Foundations" : "Advanced"}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Questions</span>
                <span>{questionCount}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Format</span>
                <span>One prompt at a time</span>
              </div>
            </div>
            {error && (
              <div role="alert" className="mt-4 rounded-lg border border-danger-border bg-danger-surface p-3 text-xs text-danger-foreground">
                <p>{error}</p>
                {error.includes("installation") && <a href="/repositories" className="mt-2 inline-block font-semibold underline">Open Repositories</a>}
              </div>
            )}
            <button
              disabled={loading || starting || !repositoryId}
              className="mt-6 inline-flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-primary text-xs font-semibold text-primary-foreground transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {starting ? (
                <>
                  <LoaderCircle className="size-4 shrink-0 animate-spin" /> <span className="truncate">{startStage || "Preparing your interview…"}</span>
                </>
              ) : (
                <>
                  Begin interview <ArrowRight className="size-4" />
                </>
              )}
            </button>
            <p className="mt-3 text-center text-[10px] leading-4 text-muted-foreground">
              Questions are generated from the repository you selected.
            </p>
          </aside>
        </form>
      </main>
    </div>
  );
}
