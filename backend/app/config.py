import os

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def normalizar_database_url(url: str) -> str:
    """Convierte URLs postgres:// o postgresql:// de Neon al driver psycopg3."""
    limpia = url.strip()
    if limpia.startswith("postgres://"):
        return "postgresql+psycopg://" + limpia.removeprefix("postgres://")
    if limpia.startswith("postgresql://"):
        return "postgresql+psycopg://" + limpia.removeprefix("postgresql://")
    return limpia


class Settings(BaseSettings):
    """Configuración del backend cargada desde variables de entorno."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = (
        "postgresql+psycopg://postgres:postgres@localhost:5432/ciber_villa_holanda"
    )
    secret_key: str = "dev-secret-key-no-usar-en-produccion"
    session_cookie_name: str = "cvh_session"
    session_cookie_secure: bool = Field(
        default_factory=lambda: bool(os.getenv("VERCEL"))
    )
    session_days: int = 30
    recovery_token_minutes: int = 30
    cors_origins: str = "http://localhost:5173"
    timezone: str = "America/Managua"

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    app_base_url: str = "http://localhost:5173"

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalizar_url(cls, valor: str) -> str:
        if isinstance(valor, str):
            return normalizar_database_url(valor)
        return valor

    @property
    def cors_origins_list(self) -> list[str]:
        """Devuelve la lista limpia de orígenes CORS permitidos."""
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


settings = Settings()
