
import { auth } from "@/lib/auth"
import { apiFetch } from "@/lib/api-client"
import { NextRequest, NextResponse } from "next/server"

export async function GET(request: NextRequest) {
    const session = await auth()

    if (!session?.user?.id) {
        return NextResponse.redirect(new URL("/", request.url))
    }

    const returnedState = request.nextUrl.searchParams.get("state")
    const storedState = request.cookies.get("github_install_state")?.value

    if (!returnedState || !storedState || returnedState !== storedState) {
        const response = NextResponse.json(
            { error: "Invalid GitHub installation state" },
            { status: 403 }
        )

        response.cookies.delete({
            name: "github_install_state",
            path: "/github/callback",
        })
        return response
    }

    const installationId = request.nextUrl.searchParams.get(
        "installation_id"
    )

    const setupAction = request.nextUrl.searchParams.get(
        "setup_action"
    )

    if (!installationId || (setupAction !== "install" && setupAction !== "update")) {
        const response = NextResponse.json(
            { error: "Invalid GitHub installation callback" },
            { status: 400 }
        )

        response.cookies.delete({
            name: "github_install_state",
            path: "/github/callback",
        })
        return response
    }

    const parsedInstallationId = Number(installationId)

    if (!Number.isSafeInteger(parsedInstallationId) || parsedInstallationId <= 0) {
        const response = NextResponse.json(
            { error: "Invalid installation ID" },
            { status: 400 }
        )

        response.cookies.delete({
            name: "github_install_state",
            path: "/github/callback",
        })
        return response
    }

    try {
        await apiFetch("/users/github-installation", {
            method: "POST",
            body: JSON.stringify({
                installation_id: parsedInstallationId,
            }),
        })

        const response = NextResponse.redirect(
            new URL("/?github=connected", request.url)
        )

        response.cookies.delete({
            name: "github_install_state",
            path: "/github/callback",
        })

        return response

    } catch {
        const response = NextResponse.redirect(
            new URL("/?github=error", request.url)
        )

        response.cookies.delete({
            name: "github_install_state",
            path: "/github/callback",
        })

        return response
    }
}
