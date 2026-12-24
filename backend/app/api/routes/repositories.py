from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_identity
from app.db.session import get_db
from app.models.code_chunk import CodeChunk
from app.models.github_installation import GitHubInstallation
from app.models.repository import Repository
from app.models.repository_file import RepositoryFile
from app.models.user import User

from app.schemas.github import RepositorySelectionRequest
from app.services.github import (
    get_repository_tree as fetch_github_repository_tree,
)
from app.services.chunk_retrieval import get_repository_chunks
from uuid import UUID
from app.services.repository_sync import run_repository_sync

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

    installation_id = installation.installation_id
    db.commit()
    tree = await fetch_github_repository_tree(
        installation_id,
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


@router.post("/sync", status_code=status.HTTP_202_ACCEPTED)
async def sync_repository(
    selection: RepositorySelectionRequest,
    background_tasks: BackgroundTasks,
    user_id: Annotated[str, Depends(get_current_identity)],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.execute(
        select(User).where(User.auth_subject == user_id)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    installation = db.execute(
        select(GitHubInstallation).where(
            GitHubInstallation.user_id == user.id
        )
    ).scalar_one_or_none()

    if installation is None:
        raise HTTPException(
            status_code=404,
            detail="GitHub account not connected",
        )

    user_record_id = user.id
    installation_record_id = installation.id
    installation_id = installation.installation_id
    db.commit()

    repository_data = {
        "user_id": user_record_id,
        "installation_record_id": installation_record_id,
        "github_repo_id": selection.github_repo_id,
        "name": selection.name,
        "full_name": selection.full_name,
        "owner": selection.owner,
        "default_branch": selection.default_branch,
        "is_private": selection.is_private,
        "html_url": selection.html_url,
        "description": selection.description,
    }

    repository = db.execute(
        select(Repository).where(
            Repository.user_id == user_record_id,
            Repository.github_repo_id == selection.github_repo_id,
        ).with_for_update()
    ).scalar_one_or_none()

    should_schedule = True
    try:
        if repository is not None:
            if repository.sync_status in ("pending", "processing") or (
                repository.sync_status == "completed" and not selection.force
            ):
                should_schedule = False
        else:
            repository = Repository(**repository_data)
            db.add(repository)

        if should_schedule:
            for field, value in repository_data.items():
                setattr(repository, field, value)
            repository.sync_status = "pending"
            repository.sync_error = None
            db.commit()
            db.refresh(repository)

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        repository = db.execute(
            select(Repository).where(
                Repository.user_id == user.id,
                Repository.github_repo_id == selection.github_repo_id,
            )
        ).scalar_one_or_none()
        if repository is None or repository.sync_status not in ("pending", "processing"):
            raise
        should_schedule = False
    except Exception:
        db.rollback()
        raise

    if should_schedule:
        background_tasks.add_task(
            run_repository_sync,
            repository_id=repository.id,
            installation_id=installation_id,
            github_repo_id=selection.github_repo_id,
        )

    return {
        "message": "Repository sync queued successfully",
        "repository_id": str(repository.id),
        "name": repository.name,
        "full_name": repository.full_name,
        "sync_status": repository.sync_status,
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

    if repository.sync_status != "completed":
        raise HTTPException(status_code=409, detail="Repository indexing is not complete")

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


@router.get("/{repository_id}/sync-status")
def get_repository_sync_status(
    repository_id: UUID,
    user_id: Annotated[str, Depends(get_current_identity)],
    db: Annotated[Session, Depends(get_db)],
):
    user = db.execute(
        select(User).where(User.auth_subject == user_id)
    ).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    repository = db.execute(
        select(Repository).where(
            Repository.id == repository_id,
            Repository.user_id == user.id,
        )
    ).scalar_one_or_none()
    if repository is None:
        raise HTTPException(status_code=404, detail="Repository not found")

    total_chunks = db.execute(
        select(func.count())
        .select_from(Repository)
        .join(RepositoryFile, RepositoryFile.repository_id == Repository.id)
        .join(CodeChunk, CodeChunk.repository_file_id == RepositoryFile.id)
        .where(Repository.id == repository.id)
    ).scalar_one() if repository.sync_status == "completed" else None

    return {
        "repository_id": str(repository.id),
        "repository_name": repository.full_name,
        "sync_status": repository.sync_status,
        "last_synced_at": repository.last_synced_at,
        "total_chunks": total_chunks,
    }
