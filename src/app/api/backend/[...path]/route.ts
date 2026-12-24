import { apiFetch, BackendApiError } from "@/lib/api-client";
import { NextRequest, NextResponse } from "next/server";

type Context = { params: Promise<{ path: string[] }> };

async function forward(request: NextRequest, context: Context) {
  const { path } = await context.params;
  const query = request.nextUrl.search;
  const endpoint = `/${path.map(encodeURIComponent).join("/")}${query}`;
  try {
    const body = request.method === "GET" ? undefined : await request.text();
    const result = await apiFetch<unknown>(endpoint, { method: request.method, body });
    return NextResponse.json(result);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Backend request failed";
    const status = error instanceof BackendApiError ? error.status : /Unauthenticated/.test(message) ? 401 : 502;
    return NextResponse.json({ detail: message }, { status });
  }
}

export const GET = forward;
export const POST = forward;
