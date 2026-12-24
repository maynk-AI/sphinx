
from pydantic import BaseModel, EmailStr, HttpUrl, ConfigDict


class UserSyncRequest(BaseModel):
    name: str | None = None
    email: EmailStr | None = None
    avatar_url: HttpUrl | None = None

    model_config = ConfigDict(str_strip_whitespace=True)
