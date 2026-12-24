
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

function getErrorMessage(data: unknown, status: number): string {
  if (data && typeof data === "object" && "detail" in data) {
    const detail = data.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (item && typeof item === "object" && "msg" in item) {
            return String(item.msg);
          }

          return String(item);
        })
        .join("; ");
    }
  }

  return `Request failed (${status})`;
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

  const response = await fetch(`/api/backend${path}`, {
    ...init,
    headers,
  });

  const contentType = response.headers.get("content-type") ?? "";

  let data: unknown = null;

  if (contentType.includes("application/json")) {
    data = await response.json().catch(() => null);
  } else {
    data = await response.text().catch(() => null);
  }

  if (!response.ok) {
    throw new Error(getErrorMessage(data, response.status));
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
  return error instanceof Error
    ? error.message
    : "Something went wrong. Please try again.";
}
