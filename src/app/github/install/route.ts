
import { randomBytes } from "crypto"
import { NextResponse } from "next/server"
import { auth } from "@/lib/auth"

export async function GET(request: Request) {
    const session = await auth()

    if (!session?.user?.id) {
        return NextResponse.redirect(new URL("/", request.url))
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
