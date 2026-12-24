import { apiFetchResult, BackendApiError } from "@/lib/api-client";
import { NextRequest, NextResponse } from "next/server";

type Context = { params: Promise<{ path: string[] }> };

async function forward(request: NextRequest, context: Context) {
  const { path } = await context.params;
  const query = request.nextUrl.search;
  const endpoint = `/${path.map(encodeURIComponent).join("/")}${query}`;
  try {
    const body = request.method === "GET" ? undefined : await request.text();
    const result = await apiFetchResult<unknown>(endpoint, { method: request.method, body, signal: request.signal });
    return NextResponse.json(result.data, { status: result.status });
  } catch (error) {
    const status = error instanceof BackendApiError ? error.status : /Unauthenticated/.test(error instanceof Error ? error.message : "") ? 401 : 502;
    const detail = status === 401 ? "Your session has expired. Please sign in again." : status === 404 ? "The requested item could not be found." : status === 409 ? "This action is already in progress or is not available right now." : status === 503 ? "The service is temporarily unavailable. Please try again." : "We couldn’t complete that request. Please try again.";
    console.error("Backend proxy failed", endpoint, status, error);
    const message = error instanceof BackendApiError && status < 500 ? error.message : detail;
    return NextResponse.json({ detail: message }, { status });
  }
}

export const GET = forward;
export const POST = forward;
