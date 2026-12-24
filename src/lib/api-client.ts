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
    try {
        response = await fetch(targetUrl, { ...options, headers, cache: "no-store", signal: options.signal ?? AbortSignal.timeout(12_000) })
    } catch (error) {
        const cause = error instanceof Error ? (error as Error & { cause?: { code?: string; message?: string } }).cause : undefined
        const reason = cause?.code || cause?.message || (error instanceof Error ? error.message : "unknown network error")
        throw new BackendApiError(`Cannot reach the FastAPI backend at ${backendOrigin.origin} (${reason}). Check that the backend is running and that BACKEND_URL points to its listening address.`, 503)
    }
    if(!response.ok){
        const payload = await response.json().catch(() => null) as { detail?: unknown } | null
        const detail = typeof payload?.detail === "string" ? payload.detail : `Backend request failed (${response.status})`
        throw new BackendApiError(detail, response.status)
    }

    return response.json() as Promise<T>
}
