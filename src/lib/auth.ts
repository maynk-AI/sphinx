import NextAuth from "next-auth"
import GitHub from "next-auth/providers/github"

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [GitHub],
  callbacks:{
    async jwt({ token, profile }) {
      if (profile && "id" in profile && "login" in profile) {
        token.githubId = String(profile.id)
        token.githubLogin = String(profile.login)
      }
      if (token.githubId) token.sub = token.githubId
      return token
    },
    async session({session,token}){
      if(session.user && token.sub){
        session.user.id = token.sub
        session.user.githubId = token.githubId ?? token.sub
        session.user.githubLogin = token.githubLogin ?? null
      }
      return session
    }
  }
})
