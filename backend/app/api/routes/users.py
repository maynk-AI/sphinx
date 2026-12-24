
import logging
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    get_current_github_identity,
    get_current_identity,
    get_current_user,
)
from app.db.session import get_db
from app.models.github_installation import GitHubInstallation
from app.models.user import User
from app.schemas.github import GitHubInstallationRequest
from app.schemas.user import UserSyncRequest
from app.services.github import (
    get_github_installation,
    get_installation_repositories,
    get_user_account_installation,
)

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)
logger = logging.getLogger(__name__)


async def resolve_installation(
    db: Session,
    user_id,
    github_account_id: str,
) -> GitHubInstallation:
    installation = db.execute(
        select(GitHubInstallation).where(
            GitHubInstallation.user_id == user_id
        )
    ).scalar_one_or_none()

    if installation is not None:
        if installation.account_type != "User":
            return installation
        try:
            data = await get_github_installation(installation.installation_id)
            if str((data.get("account") or {}).get("id")) == github_account_id:
                return installation
        except Exception:
            logger.warning("Stored installation failed verification", exc_info=True)

    try:
        found = await get_user_account_installation(github_account_id)
    except Exception as error:
        logger.exception("GitHub installation recovery failed")
        raise HTTPException(
            status_code=503,
            detail="Unable to check the GitHub App connection right now",
        ) from error

    if found is None:
        raise HTTPException(status_code=404, detail="GitHub account not connected")

    account = found.get("account") or {}
    if account.get("type") != "User" or str(account.get("id")) != github_account_id:
        raise HTTPException(status_code=403, detail="GitHub installation ownership could not be verified")

    if installation is None:
        installation = GitHubInstallation(
            user_id=user_id,
            installation_id=found["id"],
            account_login=account["login"],
            account_type=account["type"],
        )
        db.add(installation)
    else:
        installation.installation_id = found["id"]
        installation.account_login = account["login"]
        installation.account_type = account["type"]

    try:
        db.commit()
        db.refresh(installation)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This GitHub installation is already linked to another account",
        ) from error

    return installation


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
    github_identity: Annotated[tuple[str, str | None], Depends(get_current_github_identity)],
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

    github_account_id, _ = github_identity

    statement = select(GitHubInstallation).where(
        GitHubInstallation.installation_id == installation.installation_id
    )

    install_owner = db.execute(statement).scalar_one_or_none()
    if install_owner is not None and install_owner.user_id != user_record_id:
        raise HTTPException(
            status_code=409,
            detail="Installation belongs to another user",
        )

    user_installation = db.execute(
        select(GitHubInstallation).where(
            GitHubInstallation.user_id == user_record_id
        )
    ).scalar_one_or_none()

    if account.get("type") == "User":
        if str(account.get("id")) != github_account_id:
            raise HTTPException(
                status_code=403,
                detail="This GitHub installation could not be verified as belonging to your account",
            )
    elif (
        user_installation is None
        or user_installation.account_type != account.get("type")
        or user_installation.account_login.casefold() != account["login"].casefold()
    ):
        raise HTTPException(
            status_code=403,
            detail="Organization installations cannot be linked without an existing verified connection",
        )

    if user_installation is None:
        user_installation = GitHubInstallation(
            user_id=user_record_id,
            installation_id=installation.installation_id,
            account_login=account["login"],
            account_type=account["type"],
        )
        db.add(user_installation)
    else:
        user_installation.installation_id = installation.installation_id
        user_installation.account_login = account["login"]
        user_installation.account_type = account["type"]

    db.commit()

    return {"message": "GitHub installation saved"}


@router.get("/github-repositories")
async def get_user_github_repositories(
    user_id: Annotated[str, Depends(get_current_identity)],
    github_identity: Annotated[tuple[str, str | None], Depends(get_current_github_identity)],
    db: Annotated[Session, Depends(get_db)]
):
    user = db.execute(
        select(User).where(User.auth_subject == user_id)
    ).scalar_one_or_none()

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    github_account_id, _ = github_identity
    installation = await resolve_installation(db, user.id, github_account_id)
    installation_id = installation.installation_id
    db.commit()
    repositories = await get_installation_repositories(installation_id)

    return {"repositories": repositories}
