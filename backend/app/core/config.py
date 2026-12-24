from pathlib import Path
from pydantic_settings import BaseSettings,SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]

class Settings(BaseSettings):
    database_url:str
    direct_url:str
    service_token_secret: str
    github_app_id: str
    github_app_private_key_path: str

    hf_token: str
    sphinx_model: str

    model_config = SettingsConfigDict(
        env_file = BACKEND_ROOT / ".env",
        env_file_encoding = "utf-8",
        extra = "ignore"
)
settings = Settings()  # pyright: ignore[reportCallIssue]