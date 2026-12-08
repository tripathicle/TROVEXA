from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEV_SECRET = "dev-only-change-me-0123456789abcdef"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    database_url: str = "postgresql+psycopg://trovexa:trovexa@localhost:5432/trovexa"

    jwt_secret: str = INSECURE_DEV_SECRET
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7

    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    enable_security_lab: bool = False
    enable_waf_lab: bool = False
    trust_proxy_headers: bool = False
    cookie_secure: bool = True
    rate_limit_enabled: bool = True
    upload_max_bytes: int = 2_000_000
    applicationinsights_connection_string: str | None = None

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def labs_enabled(self) -> bool:
        return (
            self.environment != "production"
            and (self.enable_security_lab or self.enable_waf_lab)
        )

    @model_validator(mode="after")
    def _production_guards(self) -> "Settings":
        if self.environment == "production":
            if self.jwt_secret == INSECURE_DEV_SECRET or len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be set to a strong value in production")
            if self.enable_security_lab or self.enable_waf_lab:
                raise ValueError("security/WAF lab features must be disabled in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
