
import "server-only"

import { apiFetch } from "@/lib/api-client"

export interface GitHubRepository {
    id: number
    name: string
    full_name: string
    description: string | null
    private: boolean
    html_url: string
    language: string | null
    default_branch: string
    updated_at: string
}

interface GitHubRepositoriesResponse {
    repositories: GitHubRepository[]
}

export async function getGitHubRepositories() {
    const result = await apiFetch<GitHubRepositoriesResponse>(
        "/users/github-repositories"
    )

    return result.repositories
}
