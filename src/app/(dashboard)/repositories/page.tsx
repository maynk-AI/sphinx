"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Check,
  ExternalLink,
  FolderGit2,
  GitBranch,
  LoaderCircle,
  LockKeyhole,
  RefreshCw,
  Search,
} from "lucide-react";
import { DashboardHeader } from "@/components/dashboard/dashboard-header";
import { errorMessage, frontendApi } from "@/lib/frontend-api";

type GitHubRepo = {
  id: number;
  name: string;
  full_name: string;
  description: string | null;
  private: boolean;
  html_url: string;
  language: string | null;
  default_branch: string;
  updated_at: string;
};
type RepositorySyncResponse = {
  message: string;
  repository_id: string;
  name: string;
  full_name: string;
  sync_status: "pending";
};

type RepositorySyncStatus = {
  repository_id: string;
  repository_name: string;
  sync_status: "pending" | "processing" | "completed" | "failed";
  last_synced_at: string | null;
  total_chunks: number | null;
};

export default function RepositoriesPage() {
  const [repos, setRepos] = useState<GitHubRepo[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState<number | null>(null);
  const [syncStage, setSyncStage] = useState("");
  const [synced, setSynced] = useState<number[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const loadSequence = useRef(0);
  const syncController = useRef<AbortController | null>(null);

  const load = () => {
    const sequence = ++loadSequence.current;
    setLoading(true);
    setError("");
    frontendApi<{ repositories: GitHubRepo[] }>("/users/github-repositories")
      .then((result) => {
        if (sequence === loadSequence.current) setRepos(result.repositories);
      })
      .catch((reason) => {
        if (sequence === loadSequence.current) setError(errorMessage(reason));
      })
      .finally(() => {
        if (sequence === loadSequence.current) setLoading(false);
      });
  };
  useEffect(() => {
    void Promise.resolve().then(load);
  }, []);
  useEffect(() => () => syncController.current?.abort(), []);
  const filtered = useMemo(
    () =>
      repos.filter((repo) =>
        `${repo.full_name} ${repo.description ?? ""} ${repo.language ?? ""}`
          .toLowerCase()
          .includes(query.toLowerCase()),
      ),
    [repos, query],
  );

  
async function syncRepository(repo: GitHubRepo) {
  if (syncController.current) return;
  const controller = new AbortController();
  syncController.current = controller;
  setSyncing(repo.id);
  setSyncStage("Preparing repository…");
  setError("");
  setNotice("");

  try {
    const result = await frontendApi<RepositorySyncResponse>(
      "/repositories/sync",
      {
        method: "POST",
        signal: controller.signal,
        body: JSON.stringify({
          github_repo_id: repo.id,
          name: repo.name,
          full_name: repo.full_name,
          owner: repo.full_name.split("/")[0],
          default_branch: repo.default_branch,
          is_private: repo.private,
          html_url: repo.html_url,
          description: repo.description,
        }),
      },
    );

    const repositoryId = result.repository_id;

    setSyncStage("Waiting for synchronization to start…");
    let syncStatus: RepositorySyncStatus | null = null;

    for (let attempt = 0; attempt < 120; attempt++) {
      await new Promise((resolve) => setTimeout(resolve, Math.min(2000 + attempt * 50, 5000)));

      syncStatus = await frontendApi<RepositorySyncStatus>(
        `/repositories/${repositoryId}/sync-status`,
        { signal: controller.signal },
      );

      if (syncStatus.sync_status === "completed") {
        break;
      }

      if (syncStatus.sync_status === "failed") {
        throw new Error("Repository synchronization didn’t finish. Please try again.");
      }
      setSyncStage(syncStatus.sync_status === "pending" ? "Waiting to start…" : "Processing and indexing source files…");
    }

    if (syncStatus?.sync_status !== "completed") {
      throw new Error(
        "We couldn’t confirm that synchronization finished. It may still be running; check its status before retrying.",
      );
    }

    setSyncStage("Finishing up…");
    setSynced((current) => [
      ...new Set([...current, repo.id]),
    ]);

    setNotice(
      `${repo.full_name} is ready. ${syncStatus.total_chunks ?? 0} code chunks indexed.`,
    );

  } catch (reason) {
    if (!controller.signal.aborted) setError(errorMessage(reason));
  } finally {
    if (!controller.signal.aborted) {
      syncController.current = null;
      setSyncing(null);
      setSyncStage("");
    }
  }
}


  return (
    <div className="min-h-svh">
      <DashboardHeader />
      <main className="mx-auto w-full max-w-[1280px] px-5 py-8 sm:px-8 lg:px-10 lg:py-10">
        <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
          <div>
            <p className="mb-2 text-[11px] font-semibold uppercase tracking-[.15em] text-primary">
              SOURCE CODE
            </p>
            <h2 className="text-[30px] font-semibold tracking-[-.035em] sm:text-[36px]">
              Repositories
            </h2>
            <p className="mt-2 max-w-xl text-sm leading-6 text-muted-foreground">
              Bring a project into your practice space. SPHINX will use its code
              to ground your interview questions.
            </p>
          </div>
          <a
            href="/github/install"
            className="inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-lg bg-primary px-4 text-xs font-semibold text-primary-foreground transition hover:brightness-110"
          >
            <GitBranch className="size-4" /> Connect GitHub
          </a>
        </div>
        <div className="mt-8 rounded-xl border border-border bg-card">
          <div className="flex flex-col gap-3 border-b border-border p-4 sm:flex-row sm:items-center sm:justify-between sm:px-5">
            <div>
              <h3 className="text-sm font-semibold">Available repositories</h3>
              <p className="mt-1 text-xs text-muted-foreground">
                Visible through your GitHub App installation
              </p>
            </div>
            <div className="relative w-full sm:w-64">
              <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Find a repository"
                className="h-9 w-full rounded-lg border border-input bg-background pl-9 pr-3 text-xs outline-none placeholder:text-muted-foreground focus:border-primary focus:ring-2 focus:ring-primary/20"
              />
            </div>
          </div>
          {error && (
            <div
              role="alert"
              className="m-4 flex flex-col gap-3 rounded-lg border border-danger-border bg-danger-surface p-4 text-sm text-danger-foreground sm:flex-row sm:items-center sm:justify-between"
            >
              <span>{error}</span>
              {error.toLowerCase().includes("installation") ||
              error.toLowerCase().includes("connected") || error.toLowerCase().includes("github account") ? (
                <Link
                  href="/github/install"
                  className="shrink-0 font-semibold text-danger"
                >
                  Connect GitHub →
                </Link>
              ) : (
                <button
                  onClick={load}
                  className="shrink-0 font-semibold text-danger hover:underline"
                >
                  Try again
                </button>
              )}
            </div>
          )}
          {loading ? (
            <div className="space-y-3 p-5">
              {[1, 2, 3].map((item) => (
                <div
                  key={item}
                  className="h-[76px] animate-pulse rounded-lg bg-muted"
                />
              ))}
            </div>
          ) : !error && filtered.length === 0 ? (
            <div className="flex min-h-56 flex-col items-center justify-center px-6 py-10 text-center">
              <FolderGit2 className="size-7 text-muted-foreground" />
              <p className="mt-4 text-sm font-medium">
                {query ? "No matching repositories" : "No repositories found"}
              </p>
              <p className="mt-1 max-w-sm text-xs leading-5 text-muted-foreground">
                {query
                  ? "Try a different name or language."
                  : "Check your GitHub App access or connect an account with repositories."}
              </p>
            </div>
          ) : (
            <div className="divide-y divide-border">
              {filtered.map((repo) => (
                <div
                  key={repo.id}
                  className="flex flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:gap-4 sm:px-5"
                >
                  <div className="flex min-w-0 flex-1 items-start gap-3">
                    <div className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground">
                      <FolderGit2 className="size-4" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <a
                          target="_blank"
                          rel="noreferrer"
                          href={repo.html_url}
                          className="truncate text-[13px] font-semibold hover:text-primary"
                        >
                          {repo.full_name}
                          <ExternalLink className="ml-1 inline size-3 text-muted-foreground" />
                        </a>
                        {repo.private && (
                          <span className="inline-flex items-center gap-1 rounded-full border border-border px-2 py-0.5 text-[9px] text-muted-foreground">
                            <LockKeyhole className="size-2.5" /> Private
                          </span>
                        )}
                      </div>
                      <p className="mt-1 line-clamp-1 text-xs text-muted-foreground">
                        {repo.description || "No description provided"}
                      </p>
                      <div className="mt-2 flex items-center gap-3 text-[10px] text-muted-foreground">
                        <span>{repo.language || "Unknown language"}</span>
                        <span>·</span>
                        <span className="inline-flex items-center gap-1">
                          <GitBranch className="size-3" /> {repo.default_branch}
                        </span>
                      </div>
                    </div>
                  </div>
                  <button
                    disabled={syncing !== null}
                    onClick={() => syncRepository(repo)}
                    className="inline-flex h-9 items-center justify-center gap-2 rounded-lg border border-border px-3 text-xs font-semibold transition hover:bg-accent disabled:cursor-wait disabled:opacity-60"
                  >
                    {syncing === repo.id ? (
                      <LoaderCircle className="size-3.5 animate-spin" />
                    ) : synced.includes(repo.id) ? (
                      <Check className="size-3.5 text-success-foreground" />
                    ) : (
                      <RefreshCw className="size-3.5" />
                    )}
                    {syncing === repo.id
                      ? <span title={syncStage} className="max-w-36 truncate">{syncStage || "Syncing…"}</span>
                      : synced.includes(repo.id)
                        ? "Synced"
                        : "Sync repository"}
                    <ArrowRight className="size-3.5 text-muted-foreground" />
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>
        {notice && (
          <div
            role="status"
            className="mt-4 rounded-lg border border-success-border bg-success-surface px-4 py-3 text-sm text-success-foreground"
          >
            {notice}
          </div>
        )}
      </main>
    </div>
  );
}
