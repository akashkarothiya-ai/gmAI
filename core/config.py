from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).parent.parent


class Settings(BaseSettings):
    gmail_email: str = Field(..., description="Gmail account email address")
    gmail_password: SecretStr = Field(..., description="Gmail app password")

    gmail_imap_server: str = "imap.gmail.com"
    gmail_imap_port: int = 993

    llm_provider: Literal["openai", "anthropic", "ollama"] = "ollama"
    llm_model_name: str = "mistral"

    environment: str = "development"

    max_emails_to_fetch: int = 100
    days_to_fetch: int = 1
    user_name: str = Field(default="", description="User's name for personalization (defaults to email username)")

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        v = v.lower()
        if v not in allowed:
            raise ValueError(f"environment must be one of {allowed}")
        return v

@lru_cache
def get_settings() -> Settings:
    return Settings()
