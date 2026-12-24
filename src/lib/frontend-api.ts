
export type Difficulty = "easy" | "hard";

export type QuestionCategory =
  | "project_specific"
  | "technical_fundamentals"
  | "code_reasoning"
  | "debugging"
  | "internship_readiness";

export type QuestionStatus = "pending" | "answered" | "evaluated";

export type EvaluationStatus = "pending" | "completed" | "failed";

export interface Repository {
  id: string;
  github_repo_id: number;
  name: string;
  full_name: string;
  owner: string;
  default_branch: string;
  is_private: boolean;
  html_url: string;
  description: string | null;
  language?: string | null;
  updated_at?: string;
  last_synced_at?: string | null;
}

export interface InterviewSession {
  id: string;
  repository_id: string;
  status: string;
  difficulty: string;
  question_count: number;
  overall_score: number | null;
  started_at: string;
  completed_at: string | null;
}

export interface InterviewQuestion {
  id: string;
  session_id: string;
  parent_question_id: string | null;
  position: number;
  question: string;
  difficulty: Difficulty;
  category: QuestionCategory;
  related_files: string[];
  status: QuestionStatus;
  created_at: string;
}

export interface InterviewAnswer {
  id: string;
  question_id: string;
  content: string;
  submitted_at: string;
}

export interface CriterionResult {
  criterion: string;
  weight: number;
  level: "met" | "partial" | "missed";
  evidence: string;
  feedback: string;
}

export interface Evaluation {
  id: string;
  answer_id: string;
  score: number | null;
  criteria_results: CriterionResult[] | null;
  feedback: Record<string, unknown> | null;
  status: EvaluationStatus;
  error_message: string | null;
  created_at: string;
  evaluated_at: string | null;
}

export interface InterviewQuestionResult {
  question: InterviewQuestion;
  answer: InterviewAnswer | null;
  evaluation: Evaluation | null;
}

export interface InterviewResult {
  session: InterviewSession;
  questions: InterviewQuestionResult[];
}

export interface InterviewHistory {
  sessions: InterviewSession[];
}

function getErrorMessage(status: number, path: string): string {
  if (status === 401) return "Your session has expired. Please sign in again.";
  if (status === 403) return "You don’t have access to this item.";
  if (status === 404 && path === "/users/github-repositories") return "SPHINX hasn’t linked your GitHub App installation yet. Open Repositories and choose Connect GitHub to finish setup.";
  if (status === 404) return "The requested item could not be found.";
  if (status === 409) return "This action is already underway or is not available right now.";
  if (status === 422) return "Some information is missing or invalid. Check your choices and try again.";
  if (status >= 500) return "We couldn’t reach the service just now. Please try again shortly.";
  return "We couldn’t complete that request. Please try again.";
}

export async function frontendApi<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);

  headers.set("Accept", "application/json");

  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(`/api/backend${path}`, {
      ...init,
      headers,
      signal: init.signal
        ? AbortSignal.any([init.signal, AbortSignal.timeout(150_000)])
        : AbortSignal.timeout(150_000),
    });
  } catch (reason) {
    if (reason instanceof DOMException && (reason.name === "AbortError" || reason.name === "TimeoutError")) {
      throw new Error("This is taking longer than expected. Please try again; background work may still be running.");
    }
    throw new Error("We couldn’t reach SPHINX right now. Check your connection and try again.");
  }

  const contentType = response.headers.get("content-type") ?? "";

  let data: unknown = null;

  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  } else {
    data = await response.text().catch(() => null);
  }

  if (!response.ok) {
    const detail = (data as { detail?: unknown } | null)?.detail;
    const useOwn = response.status >= 500 || typeof detail !== "string" ||
      (path === "/users/github-repositories" && response.status === 404);
    throw new Error(useOwn ? getErrorMessage(response.status, path) : detail);
  }

  return data as T;
}

export function formatDate(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "—";
  }

  return new Intl.DateTimeFormat(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(date);
}

export function errorMessage(error: unknown): string {
  if (error instanceof DOMException && (error.name === "AbortError" || error.name === "TimeoutError")) {
    return "This is taking longer than expected. Please try again; background work may still be running.";
  }
  return error instanceof Error
    ? error.message
    : "Something went wrong. Please try again.";
}
