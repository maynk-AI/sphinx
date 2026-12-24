from pydantic import BaseModel, Field

class GitHubInstallationRequest(BaseModel):
    installation_id: int

class RepositorySelectionRequest(BaseModel):
    force: bool = False
    github_repo_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=255)
    full_name: str = Field(min_length=3, max_length=512)
    owner: str = Field(min_length=1, max_length=255)
    default_branch: str = Field(min_length=1, max_length=255)
    is_private: bool
    html_url: str = Field(min_length=1, max_length=1000)
    description: str | None = Field(default=None, max_length=2000)
