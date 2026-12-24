import "server-only"
import { SignJWT } from "jose";
import { auth } from "./auth";

const secret = process.env.SERVICE_TOKEN_SECRET

if (!secret) {
    throw new Error("Missing SERVICE_TOKEN_SECRET")
}

const secretKey = new TextEncoder().encode(secret)

export async function createServiceToken(userId:string, githubId?:string, githubLogin?:string | null){
    const token = await new SignJWT({ github_id: githubId, github_login: githubLogin })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(userId)
    .setIssuer("sphinx-web")
    .setAudience("sphinx-api")
    .setIssuedAt()
    .setExpirationTime("5m")
    .sign(secretKey)

    return token
}

export async function getServiceToken(){
    const session = await auth()

    if (!session?.user?.id) {
        throw new Error("Unauthenticated")
    }

    return createServiceToken(session.user.id, session.user.githubId, session.user.githubLogin)

}
