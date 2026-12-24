import "server-only"
import {getServiceToken} from "@/lib/service-token"

export class BackendApiError extends Error {
    constructor(message: string, public readonly status: number) {
        super(message)
        this.name = "BackendApiError"
    }
}

export async function apiFetch<T>(
    path:string,
    options:RequestInit = {}
):Promise<T>{
    return (await apiFetchResult<T>(path, options)).data
}

export async function apiFetchResult<T>(
    path: string,
    options: RequestInit = {},
): Promise<{ data: T; status: number }> {
    const configuredUrl = process.env.BACKEND_URL?.trim()

    if(!configuredUrl){
        throw new BackendApiError("BACKEND_URL is missing. Set it in .env.local to the FastAPI origin (for example, http://127.0.0.1:8000).", 503)
    }

    let backendOrigin: URL
    try {
        backendOrigin = new URL(configuredUrl)
        if (!['http:', 'https:'].includes(backendOrigin.protocol) || backendOrigin.username || backendOrigin.password) {
            throw new Error("Expected an http(s) origin without credentials")
        }
    } catch {
        throw new BackendApiError("BACKEND_URL must be a valid http(s) FastAPI origin, such as http://127.0.0.1:8000.", 503)
    }
    const targetUrl = new URL(path.replace(/^\/+/, ""), `${backendOrigin.origin}/`)

    const token = await getServiceToken()
    const headers = new Headers(options.headers)

    headers.set("Authorization",`Bearer ${token}`)

    if(options.body){
        headers.set("Content-Type","application/json")
    }

    let response: Response
    const timeoutMs = path === "/users/sync" || path === "/users/github-installation"
        ? 70_000
        : path === "/repositories/sync"
        ? 15_000
        : path.includes("/generate-question") || path.includes("/evaluate") || path.includes("/follow-up")
          ? 120_000
          : path.includes("github-repositories")
            ? 90_000
            : path.includes("/tree")
              ? 60_000
              : path.includes("github-installation")
                ? 30_000
            : 15_000
    try {
        response = await fetch(targetUrl, { ...options, headers, cache: "no-store", signal: options.signal ?? AbortSignal.timeout(timeoutMs) })
    } catch (error) {
        if (options.signal?.aborted) throw error
        console.error("FastAPI connection failed", {
            path,
            reason: error instanceof Error ? error.message : "Unknown network error",
        })
        throw new BackendApiError("The service is taking longer than expected or is temporarily unavailable. Please try again.", 503)
    }
    if(!response.ok){
        const payload = await response.json().catch(() => null) as { detail?: unknown } | null
        const detail = typeof payload?.detail === "string" ? payload.detail : `Backend request failed (${response.status})`
        throw new BackendApiError(detail, response.status)
    }

    const data = await response.json() as T
    return { data, status: response.status }
}
