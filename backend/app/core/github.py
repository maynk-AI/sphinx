import time
import jwt
from app.core.config import BACKEND_ROOT, settings


def create_github_app_token() -> str:
    if settings.github_app_private_key:
        private_key = settings.github_app_private_key.replace("\\n", "\n")
    elif settings.github_app_private_key_path:
        private_key_path = BACKEND_ROOT / settings.github_app_private_key_path
        private_key = private_key_path.read_text()
    else:
        raise ValueError("GitHub App private key is not configured")

    now = int(time.time())

    payload = {
        "iat": now - 60,
        "exp": now + 540,
        "iss": settings.github_app_id,
    }

    token = jwt.encode(
        payload,
        private_key,
        algorithm="RS256",
    )

    return token