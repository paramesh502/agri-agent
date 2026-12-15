from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> backend/data/agriagent.db
_DEFAULT_SQLITE = Path(__file__).resolve().parents[2] / "data" / "agriagent.db"


class Settings(BaseSettings):
    # LLM — free tier
    groq_api_key: str = ""         # console.groq.com — Llama 3.3 70B, free
    gemini_api_key: str = ""       # aistudio.google.com — vision, free

    # Database: SQLite file by default (zero setup). Set DATABASE_URL to a
    # postgresql+asyncpg:// URL to use PostgreSQL (docker-compose does this).
    database_url: str = f"sqlite+aiosqlite:///{_DEFAULT_SQLITE}"
    postgres_user: str = "agriagent"
    postgres_password: str = "agriagent"
    postgres_db: str = "agriagent"

    # ChromaDB
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_collection: str = "agri_knowledge"

    # Weather (free tier)
    openweather_api_key: str = ""
    openweather_base_url: str = "https://api.openweathermap.org/data/2.5"

    # Market (free)
    data_gov_api_key: str = ""

    # App
    app_env: str = "development"
    secret_key: str = "dev-secret-key-change-in-production"
    cors_origins: str = "http://localhost:3000"
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",")]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
