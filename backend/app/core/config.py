from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TRACE_",
        env_file=BACKEND_ROOT / ".env",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "TRACE"
    seed_synthetic_agents: bool = True
    log_level: str = "INFO"
    database_path: Path = BACKEND_ROOT / "data" / "trace.db"
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]
    ollama_enabled: bool = False
    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434",
        validation_alias=AliasChoices("OLLAMA_BASE_URL", "TRACE_OLLAMA_BASE_URL"),
    )
    ollama_model: str = "qwen3.5:4b"
    ollama_timeout_seconds: float = Field(default=10, gt=0, le=60)
    active_model: str | None = Field(default=None, validation_alias="TRACE_MODEL")
    light_model: str = "qwen3.5:2b"
    primary_model: str = "qwen3.5:4b"
    advanced_model: str = "qwen3.5:9b"
    inference_timeout: float | None = Field(default=None, gt=0, le=600)
    execution_mode: Literal["auto", "ollama", "deterministic"] = "auto"

    @field_validator("database_path")
    @classmethod
    def resolve_database(cls, value: Path) -> Path:
        return value if value.is_absolute() else BACKEND_ROOT / value

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        value = value.upper()
        if value not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("Use a standard Python logging level")
        return value

    @field_validator("ollama_base_url")
    @classmethod
    def local_ollama(cls, value: str) -> str:
        parsed = urlparse(value)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ValueError(
                "Ollama must use a loopback HTTP origin without credentials"
            )
        return value.rstrip("/")

    @field_validator("cors_origins")
    @classmethod
    def explicit_local_origins(cls, value: list[str]) -> list[str]:
        for origin in value:
            parsed = urlparse(origin)
            if (
                parsed.scheme != "http"
                or parsed.hostname not in {"127.0.0.1", "localhost"}
                or parsed.username
                or parsed.password
                or parsed.path
                or parsed.query
                or parsed.fragment
            ):
                raise ValueError("CORS origins must be explicit local HTTP origins")
        return value
