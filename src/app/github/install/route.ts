
import { randomBytes } from "crypto"
import { NextResponse } from "next/server"
import { auth } from "@/lib/auth"
import { apiFetch } from "@/lib/api-client"

export async function GET(request: Request) {
    const session = await auth()

    if (!session?.user?.id) {
        return NextResponse.redirect(new URL("/", request.url))
    }

    if (!new URL(request.url).searchParams.has("manage")) {
        try {
            await apiFetch("/users/github-repositories")
            return NextResponse.redirect(new URL("/repositories", request.url))
        } catch {
            console.warn("Could not verify the existing GitHub App connection")
        }
    }

    const appSlug = process.env.GITHUB_APP_SLUG

    if (!appSlug) {
        throw new Error("GITHUB_APP_SLUG is missing")
    }

    const state = randomBytes(32).toString("hex")

    const githubUrl = new URL(
        `https://github.com/apps/${appSlug}/installations/new`
    )

    githubUrl.searchParams.set("state", state)

    const response = NextResponse.redirect(githubUrl)

    response.cookies.set("github_install_state", state, {
        httpOnly: true,
        secure: process.env.NODE_ENV === "production",
        sameSite: "lax",
        path: "/github/callback",
        maxAge: 600,
    })

    return response
}
