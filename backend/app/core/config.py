from pathlib import Path
from pydantic_settings import BaseSettings,SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    database_url:str
    direct_url:str
    service_token_secret: str
    github_app_id: str
    github_app_private_key_path: str | None = None
    github_app_private_key: str | None = None

    gemini_api_key: str
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    gemini_model: str = "gemini-3.8-flash"
    gemini_fallback_model: str = "gemini-3.1-flash-lite"

    model_config = SettingsConfigDict(
        env_file = BACKEND_ROOT / ".env",
        env_file_encoding = "utf-8",
        extra = "ignore"
)
settings = Settings()  # pyright: ignore[reportCallIssue]
