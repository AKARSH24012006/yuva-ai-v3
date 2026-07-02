"""
Centralized application configuration.
All environment-dependent values are loaded here and nowhere else —
no module should read os.environ directly.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App ---
    APP_NAME: str = "YUVA AI"
    APP_ENV: Literal["local", "staging", "production"] = "local"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Security ---
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    ALGORITHM: str = "HS256"

    # --- Database ---
    POSTGRES_USER: str = "yuva"
    POSTGRES_PASSWORD: str = "yuva_dev_password"
    POSTGRES_DB: str = "yuva_ai"
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432

    @property
    def DATABASE_URL(self) -> str:
        # URL.create() percent-encodes username/password automatically
        # (RFC 3986) — raw f-string concatenation breaks the moment a
        # credential contains '@', ':', '/', '#', '?', or '%', since those
        # characters are themselves part of the URL's own syntax. A password
        # like "Akarsh@5" concatenated directly produces an unparseable URL
        # (the embedded '@' gets read as the separator between credentials
        # and host, splitting "Akarsh@5@localhost" at the wrong place).
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)

    @property
    def SYNC_DATABASE_URL(self) -> str:
        """Used by Alembic, which does not support async drivers. Same
        encoding fix as DATABASE_URL — both must stay correct since Alembic
        reads this one directly (see alembic/env.py)."""
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD,
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        ).render_as_string(hide_password=False)

    # --- Redis / Celery ---
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379

    @property
    def REDIS_URL(self) -> str:
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/0"

    CELERY_BROKER_URL: str | None = None
    CELERY_RESULT_BACKEND: str | None = None

    # --- LLM Providers ---
    OPENAI_API_KEY: str | None = None
    ANTHROPIC_API_KEY: str | None = None
    DEFAULT_LLM_PROVIDER: Literal["openai", "anthropic", "none"] = "none"

    # --- Vector store ---
    CHROMA_PERSIST_DIR: str = "./chroma_data"
    EMBEDDING_PROVIDER: Literal["sentence_transformers", "openai", "hash_fallback"] = "hash_fallback"

    # --- CORS ---
    # In production, set CORS_ORIGINS_STR in Railway to your Vercel URL, e.g.:
    # CORS_ORIGINS_STR=https://yuva-ai.vercel.app,https://yourdomain.com
    CORS_ORIGINS_STR: str = "http://localhost:5173,http://localhost:3000"

    @property
    def CORS_ORIGINS(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS_STR.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
