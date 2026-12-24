import "server-only"
import { auth } from "./auth"
import { apiFetch } from "./api-client"

export async function syncCurrentUser(){
    const session = await auth()

    if(!session?.user?.id){
        throw new Error("Unauthenticated")
    }

    return apiFetch("/users/sync",{
        method:"POST",
        body:JSON.stringify({
            name:session.user.name,
            email:session.user.email,
            avatar_url:session.user.image
        })
    })

}