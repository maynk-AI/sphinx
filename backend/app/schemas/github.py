from pydantic import BaseModel

class GitHubInstallationRequest(BaseModel):
    installation_id: int

class RepositorySelectionRequest(BaseModel):
    github_repo_id: int