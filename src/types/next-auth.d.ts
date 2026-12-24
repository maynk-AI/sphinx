import "next-auth";
import { DefaultSession } from "next-auth";
import "next-auth/jwt";

declare module "next-auth"{
    interface Session{
        user:{
            id:string,
            githubId:string,
            githubLogin:string | null,
        } & DefaultSession["user"]
    }
}

declare module "next-auth/jwt" {
    interface JWT {
        githubId?: string;
        githubLogin?: string;
    }
}
