from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


def _find_env_file() -> Path | None:
    """Look upward for the repo-root .env (absent inside Docker, where env vars are injected)."""
    for parent in Path(__file__).resolve().parents:
        candidate = parent / ".env"
        if candidate.is_file():
            return candidate
    return None


class Settings(BaseSettings):
    """All configuration comes from environment variables (pack section 8.6)."""

    model_config = SettingsConfigDict(
        env_file=_find_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["local", "test", "staging", "production"] = "local"
    log_level: str = "INFO"

    # Database
    db_host: str = "127.0.0.1"
    db_port: int = 1433
    db_name: str = "lankaestates"
    db_user: str = "sa"
    db_password: SecretStr = SecretStr("")
    db_odbc_driver: str = "ODBC Driver 18 for SQL Server"
    # Accepts the self-signed certificate of the local SQL Server container. Local only.
    db_trust_server_certificate: bool = True

    # Redis
    redis_url: str = "redis://127.0.0.1:6379/0"

    # Object storage
    s3_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = ""
    s3_secret_key: SecretStr = SecretStr("")
    s3_bucket_media: str = "lankaestates-media"

    # Auth
    jwt_secret: SecretStr = SecretStr("")
    jwt_issuer: str = "lankaestates"
    access_token_minutes: int = 15
    refresh_token_days: int = 30

    # Abuse protection
    rate_limit_enabled: bool = True

    @model_validator(mode="after")
    def _validate_secrets(self) -> Self:
        missing = [
            name
            for name in ("db_password", "jwt_secret")
            if not getattr(self, name).get_secret_value()
        ]
        if missing:
            raise ValueError(f"Missing required settings: {', '.join(missing)}")

        jwt_secret = self.jwt_secret.get_secret_value()
        if len(jwt_secret) < 32:
            raise ValueError("jwt_secret must be at least 32 characters long")
        if self.app_env in ("staging", "production") and jwt_secret.startswith("replace-with"):
            raise ValueError("jwt_secret is still the placeholder value")
        return self

    @property
    def cookie_secure(self) -> bool:
        """Cookies are marked Secure everywhere except local development and tests."""
        return self.app_env not in ("local", "test")

    @property
    def database_url(self) -> URL:
        return URL.create(
            "mssql+pyodbc",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={
                "driver": self.db_odbc_driver,
                "TrustServerCertificate": "yes" if self.db_trust_server_certificate else "no",
            },
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
