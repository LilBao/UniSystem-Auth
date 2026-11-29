from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "UniSystem Auth Service"
    app_env: str = "local"
    app_port: int = 8001
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    database_url: str = "postgresql+asyncpg://dacn:dacn@localhost:5432/dacn_auth"

    jwt_secret_key: str = "unisystem-dev-jwt-secret-key-change-in-production-32b"
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 7
    jwt_issuer: str = "unisystem-api"
    password_bcrypt_rounds: int = 12

    @model_validator(mode="after")
    def validate_limits(self) -> "Settings":
        for name in (
            "jwt_access_token_expire_minutes",
            "jwt_refresh_token_expire_days",
            "password_bcrypt_rounds",
        ):
            value = float(getattr(self, name))
            if not 0 < value < float("inf"):
                raise ValueError(f"{name} must be positive and finite")
        if not 4 <= self.password_bcrypt_rounds <= 31:
            raise ValueError("password_bcrypt_rounds must be between 4 and 31")
        if len(self.jwt_secret_key.strip()) < 16:
            raise ValueError("jwt_secret_key must be at least 16 characters long")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
