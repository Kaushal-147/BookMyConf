from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

# Points to bookmyconf/.env (two folders up from app/config.py)
BASE_DIR = Path(__file__).resolve().parent.parent.parent

class Settings(BaseSettings):
    database_url: str

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Ignore POSTGRES_USER etc. that are only for Docker
    )

settings = Settings()