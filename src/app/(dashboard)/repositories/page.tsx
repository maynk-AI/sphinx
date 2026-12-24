"use client";

import { useEffect, useMemo, useState } from "react";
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
  sync_error: string | null;
  last_synced_at: string | null;
};

type RepositoryChunksResponse = {
  repository_id: string;
  repository_name: string;
  total_chunks: number;
};

export default function RepositoriesPage() {
  const [repos, setRepos] = useState<GitHubRepo[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState<number | null>(null);
  const [synced, setSynced] = useState<number[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const load = () => {
    setLoading(true);
    setError("");
    frontendApi<{ repositories: GitHubRepo[] }>("/users/github-repositories")
      .then((result) => setRepos(result.repositories))
      .catch((reason) => setError(errorMessage(reason)))
      .finally(() => setLoading(false));
  };
  useEffect(() => {
    void Promise.resolve().then(load);
  }, []);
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
  setSyncing(repo.id);
  setError("");
  setNotice("");

  try {
    // 1. Queue the background sync.
    const result = await frontendApi<RepositorySyncResponse>(
      "/repositories/sync",
      {
        method: "POST",
        body: JSON.stringify({
          github_repo_id: repo.id,
        }),
      },
    );

    const repositoryId = result.repository_id;

    // 2. Poll until the background worker finishes.
    let syncStatus: RepositorySyncStatus | null = null;

    for (let attempt = 0; attempt < 150; attempt++) {
      await new Promise((resolve) => setTimeout(resolve, 2000));

      syncStatus = await frontendApi<RepositorySyncStatus>(
        `/repositories/${repositoryId}/sync-status`,
      );

      if (syncStatus.sync_status === "completed") {
        break;
      }

      if (syncStatus.sync_status === "failed") {
        throw new Error(
          syncStatus.sync_error || "Repository synchronization failed.",
        );
      }
    }

    // 3. Handle timeout.
    if (syncStatus?.sync_status !== "completed") {
      throw new Error(
        "Repository indexing is taking longer than expected. Check its sync status before retrying.",
      );
    }

    // 4. Retrieve the actual indexed chunk count.
    const chunks = await frontendApi<RepositoryChunksResponse>(
      `/repositories/${repositoryId}/chunks`,
    );

    setSynced((current) => [
      ...new Set([...current, repo.id]),
    ]);

    setNotice(
      `${repo.full_name} is ready. ${chunks.total_chunks} code chunks indexed.`,
    );

  } catch (reason) {
    setError(errorMessage(reason));
  } finally {
    setSyncing(null);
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
              error.toLowerCase().includes("connected") ? (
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
                    disabled={syncing === repo.id}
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
                      ? "Syncing…"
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
