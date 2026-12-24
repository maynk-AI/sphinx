
import logging
from typing import Annotated
from app.services.github import get_installation_repositories
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_identity, get_current_user
from app.db.session import get_db
from app.models.github_installation import GitHubInstallation
from app.models.user import User
from app.schemas.github import GitHubInstallationRequest
from app.schemas.user import UserSyncRequest
from app.services.github import get_github_installation

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)
logger = logging.getLogger(__name__)


@router.post("/sync")
def sync_user(
    profile: UserSyncRequest,
    user_id: Annotated[str, Depends(get_current_identity)],
    db: Annotated[Session, Depends(get_db)]
):
    statement = select(User).where(User.auth_subject == user_id)
    result = db.execute(statement)
    user = result.scalar_one_or_none()

    profile_data = profile.model_dump(exclude_unset=True)

    if "avatar_url" in profile_data:
        avatar = profile_data["avatar_url"]
        profile_data["avatar_url"] = str(avatar) if avatar else None

    if user is None:
        user = User(
            auth_subject=user_id,
            **profile_data
        )
        db.add(user)

    else:
        for field, value in profile_data.items():
            setattr(user, field, value)

    db.commit()
    db.refresh(user)

    return {
        "id": str(user.id),
        "auth_subject": user.auth_subject,
        "name": user.name,
        "email": user.email,
        "avatar_url": user.avatar_url,
        "created_at": user.created_at,
    }


@router.get("/me")
def get_me(
    current_user: Annotated[User, Depends(get_current_user)]
):
    return current_user


@router.post("/github-installation")
async def save_github_installation(
    installation: GitHubInstallationRequest,
    user_id: Annotated[str, Depends(get_current_identity)],
    db: Annotated[Session, Depends(get_db)]
):
    user_statement = select(User).where(
        User.auth_subject == user_id
    )

    user = db.execute(user_statement).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    user_record_id = user.id
    db.commit()
    try:
        github_data = await get_github_installation(
            installation.installation_id
        )
    except Exception:
        logger.exception("GitHub installation verification failed")
        raise HTTPException(
            status_code=400,
            detail="Unable to verify GitHub installation"
        )

    account = github_data.get("account")

    if not account or not account.get("login") or not account.get("type"):
        raise HTTPException(
            status_code=400,
            detail="Invalid GitHub installation details"
        )

    statement = select(GitHubInstallation).where(
        GitHubInstallation.installation_id == installation.installation_id
    )

    existing = db.execute(statement).scalar_one_or_none()

    if existing:
        if existing.user_id != user_record_id:
            raise HTTPException(
                status_code=409,
                detail="Installation belongs to another user"
            )

        existing.account_login = account["login"]
        existing.account_type = account["type"]

    else:
        new_installation = GitHubInstallation(
            user_id=user_record_id,
            installation_id=installation.installation_id,
            account_login=account["login"],
            account_type=account["type"]
        )

        db.add(new_installation)

    db.commit()

    return {"message": "GitHub installation saved"}


@router.get("/github-repositories")
async def get_user_github_repositories(
    user_id: Annotated[str, Depends(get_current_identity)],
    db: Annotated[Session, Depends(get_db)]
):
    statement = select(User).where(
        User.auth_subject == user_id
    )

    user = db.execute(statement).scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    installation_statement = select(GitHubInstallation).where(
        GitHubInstallation.user_id == user.id
    )

    installation = db.execute(
        installation_statement
    ).scalar_one_or_none()

    if installation is None:
        raise HTTPException(
            status_code=404,
            detail="GitHub account not connected"
        )

    installation_id = installation.installation_id
    db.commit()
    repositories = await get_installation_repositories(
        installation_id
    )

    return {
        "repositories": repositories
    }
