from sqlalchemy import select
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_identity
from app.db.session import get_db
from app.models.github_installation import GitHubInstallation
from app.models.repository import Repository
from app.models.user import User

from app.schemas.github import RepositorySelectionRequest
from app.services.github import (
    get_installation_repositories,
    get_repository_tree as fetch_github_repository_tree,
)
from app.services.repository_storage import process_and_store_repository

from datetime import datetime,timezone
from app.services.chunk_retrieval import get_repository_chunks
from uuid import UUID

router = APIRouter(
    prefix = ("/repositories"),
    tags = ["Repositories"]
)

@router.get("/{owner}/{repo}/tree")
async def get_repository_tree_route(
    owner:str,
    repo:str,
    branch:str,
    user_id:Annotated[str,Depends(get_current_identity)],
    db:Annotated[Session,Depends(get_db)]
):
    user = db.execute(
        select(User).where(User.auth_subject == user_id)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code = 401,
            detail="User not found"
        )

    installation = db.execute(
        select(GitHubInstallation).where(GitHubInstallation.user_id == user.id)
    ).scalar_one_or_none()

    if installation is None:
        raise HTTPException(
            status_code=404,
            detail="No GitHub installation found for user"
        )

    tree = await fetch_github_repository_tree(
        installation.installation_id,
        owner,
        repo,
        branch
    )

    return {
        "owner":owner,
        "repository":repo,
        "branch":branch,
        "tree":tree
    }

@router.post("/sync")
async def sync_repository(
    selection : RepositorySelectionRequest,
    user_id:Annotated[str,Depends(get_current_identity)],
    db:Annotated[Session,Depends(get_db)]
):
    user = db.execute(
        select(User).where(User.auth_subject == user_id)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code = 401,detail="User not found")

    installation = db.execute(
        select(GitHubInstallation).where(
            GitHubInstallation.user_id == user.id
        )
    ).scalar_one_or_none()

    if installation is None:
        raise HTTPException(
            status_code = 404,
            detail = "GitHub account not connected"
        )

    github_repositories = await get_installation_repositories(
        installation.installation_id
    )

    selected_repository = next(
        (
            repo for repo in github_repositories
            if repo["id"] == selection.github_repo_id
        ),
        None,
    )

    if selected_repository is None:
        raise HTTPException(
            status_code = 404,
            detail = "Repository not found in your GitHub installation"
        )

    repository_data = {
        "user_id" : user.id,
        "installation_record_id": installation.id,
        "github_repo_id": selected_repository["id"],
        "name": selected_repository["name"],
        "full_name": selected_repository["full_name"],
        "owner": selected_repository["owner"]["login"],
        "default_branch": selected_repository["default_branch"],
        "is_private": selected_repository["private"],
        "html_url": selected_repository["html_url"],
        "description": selected_repository["description"],
    }

    statement = select(Repository).where(
        Repository.user_id == user.id,
        Repository.github_repo_id == selection.github_repo_id
    )

    repository = db.execute(statement).scalar_one_or_none()

    try:
        if repository is None:
            repository = Repository(**repository_data)
            db.add(repository)
        else:
            for field , value in repository_data.items():
                setattr(repository , field , value)

        db.flush()

        total_chunks = await process_and_store_repository(
            db=db,
            repository_id=repository.id,
            installation_id=installation.installation_id,
            owner=repository.owner,
            repo=repository.name,
            branch=repository.default_branch,
        )

        repository.last_synced_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(repository)
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Repository synced successfully",
        "repository_id": str(repository.id),
        "name": repository.name,
        "full_name": repository.full_name,
        "total_chunks":total_chunks,
        "last_synced_at":repository.last_synced_at
    }


@router.get("/{repository_id}/chunks")
def get_repository_chunks_route(
    repository_id: UUID,
    user_id: Annotated[str, Depends(get_current_identity)],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.execute(
        select(User).where(User.auth_subject == user_id)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found",
        )

    repository = db.execute(
        select(Repository).where(
            Repository.id == repository_id,
            Repository.user_id == user.id,
        )
    ).scalar_one_or_none()

    if repository is None:
        raise HTTPException(
            status_code=404,
            detail="Repository not found",
        )

    chunks = get_repository_chunks(
        db=db,
        repository_id=repository.id,
    )

    return {
        "repository_id": str(repository.id),
        "repository_name": repository.full_name,
        "total_chunks": len(chunks),
        "chunks": chunks,
    }
