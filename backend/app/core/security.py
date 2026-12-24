
from typing import Annotated
from fastapi import Depends, status , HTTPException
from fastapi.security import HTTPBearer , HTTPAuthorizationCredentials
import jwt
from app.core.config import settings
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User

bearer_schema = HTTPBearer()

def get_current_identity(
    credentials:Annotated[HTTPAuthorizationCredentials,Depends(bearer_schema)],
) -> str:
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.service_token_secret,
            algorithms = ["HS256"],
            issuer="sphinx-web",
            audience="sphinx-api",
            options={"require":["sub","exp","iss","aud"]}
        )

        user_id = payload.get("sub")

        if not isinstance(user_id,str) or not user_id.strip():
            raise jwt.InvalidTokenError("Invalid user identity")

        return user_id
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code = status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token"
        )

def get_current_github_identity(
    credentials:Annotated[HTTPAuthorizationCredentials,Depends(bearer_schema)],
) -> tuple[str, str | None]:
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.service_token_secret,
            algorithms=["HS256"],
            issuer="sphinx-web",
            audience="sphinx-api",
            options={"require":["sub","exp","iss","aud"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
        )

    github_id = payload.get("github_id")
    github_login = payload.get("github_login")
    if not isinstance(github_id, str) or not github_id.isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="GitHub account identity is unavailable. Please sign in again.",
        )
    if github_login is not None and not isinstance(github_login, str):
        github_login = None
    return github_id, github_login

def get_current_user(
    user_id:Annotated[str,Depends(get_current_identity)],
    db:Annotated[Session,Depends(get_db)]
)->User:
    statement = select(User).where(User.auth_subject == user_id)
    result = db.execute(statement)
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    return user
