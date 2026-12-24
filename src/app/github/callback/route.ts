
import { auth } from "@/lib/auth"
import { apiFetch } from "@/lib/api-client"
import { NextRequest, NextResponse } from "next/server"

export async function GET(request: NextRequest) {
    const session = await auth()

    if (!session?.user?.id) {
        return NextResponse.redirect(new URL("/", request.url))
    }

    const back = (result: string) => {
        const response = NextResponse.redirect(
            new URL(`/repositories?github=${result}`, request.url),
        )
        response.cookies.delete({
            name: "github_install_state",
            path: "/github/callback",
        })
        return response
    }

    const params = request.nextUrl.searchParams
    const state = params.get("state")
    if (!state || state !== request.cookies.get("github_install_state")?.value) {
        return back("check")
    }

    const id = Number(params.get("installation_id"))
    if (!Number.isSafeInteger(id) || id <= 0) return back("check")

    try {
        await apiFetch("/users/github-installation", {
            method: "POST",
            body: JSON.stringify({
                installation_id: id,
            }),
        })
        return back("connected")
    } catch (error) {
        console.error("GitHub installation could not be linked", error)
        return back("error")
    }
}
