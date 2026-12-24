"""Runtime configuration. Secrets stay in the environment, never in source."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Process settings loaded from environment variables and an optional .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    evidenceops_env: Literal["local", "staging"] = "local"
    evidenceops_auth_mode: Literal["local"] = "local"
    evidenceops_integration_mode: Literal["mock", "live"] = "mock"
    evidenceops_terminology_mode: Literal["ctkg", "snomed_uk"] = "ctkg"
    evidenceops_database_url: str = (
        "postgresql+psycopg://evidenceops:evidenceops@localhost:5433/evidenceops"
    )
    evidenceops_max_concurrency: int = Field(default=3, ge=1, le=3)
    evidenceops_max_request_bytes: int = Field(default=65536, ge=1024, le=1_048_576)
    evidenceops_rate_limit_per_minute: int = Field(default=120, ge=10, le=600)
    evidenceops_revision_limit: int = Field(default=2, ge=0, le=2)
    evidenceops_model_planner: bool = False
    evidenceops_model_routing: bool = False
    evidenceops_cache_ttl_seconds: int = Field(default=300, ge=1)
    evidenceops_variant: Literal["A", "A0", "B", "C", "D"] = "C"
    evidenceops_checkpointer: Literal["memory", "postgres"] = "memory"
    evidenceops_worker_mode: Literal["offline_mock", "native_model", "hermes"] = "offline_mock"
    evidenceops_model_provider: str = ""
    evidenceops_model_name: str = ""
    evidenceops_model_base_url: str = ""
    evidenceops_model_api_key: str = ""
    evidenceops_model_timeout_seconds: int = Field(default=30, ge=1, le=120)
    evidenceops_max_model_calls: int = Field(default=12, ge=1, le=40)
    evidenceops_wall_clock_seconds: int = Field(default=60, ge=1)
    evidenceops_max_tool_calls: int = Field(default=20, ge=1)
    hermes_root: str = ""
    hermes_python: str = ""
    hermes_timeout_seconds: int = Field(default=60, ge=5, le=180)
    hermes_max_iterations: int = Field(default=6, ge=1, le=12)
    hip_base_url: str = "http://127.0.0.1:8000"
    ctkg_base_url: str = "http://127.0.0.1:8001"
    snowstorm_base_url: str = "http://127.0.0.1:8088"
    snowstorm_branch: str = "MAIN/SNOMEDCT-UK"
    snowstorm_edition: str = "SNOMEDCT-UK"
    snowstorm_fhir_version: str = ""
    evidenceops_snomed_map_path: str = ""
    evidenceops_snomed_release_path: str = ""
    hip_api_key: str = ""
    ctkg_api_key: str = ""
    evidenceops_local_analyst_token: str = "local-analyst-token"
    evidenceops_local_reviewer_token: str = "local-reviewer-token"
    evidenceops_local_other_token: str = "local-other-token"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings. Tests may clear the cache after env changes."""

    return Settings()
