"""Runtime settings, read from environment variables (prefix AUTOAPPLY_) or the
repo's git-ignored .env file. Secrets never live in code or in the database."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = REPO_ROOT / "tools"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AUTOAPPLY_", env_file=str(REPO_ROOT / ".env"), extra="ignore"
    )

    # Storage. autoapply_data/ is git-ignored: it holds personal data.
    data_dir: Path = REPO_ROOT / "autoapply_data"
    database_url: str | None = None  # default: sqlite file in data_dir

    # The original resume: read-only, hashed, never modified.
    resume_path: Path = REPO_ROOT / "documents" / "cv" / "Ayush_Gupta_Walmart_2026.pdf"
    tracker_csv: Path = REPO_ROOT / "job_search_tracker.csv"

    # Scheduling (phase 7 uses these).
    timezone: str = "Asia/Kolkata"
    scan_times: str = "08:00,14:00,20:00"

    # Politeness.
    http_timeout: float = 25.0
    min_host_interval: float = 1.5  # seconds between requests to one host
    max_retries: int = 3
    max_jobs_per_company: int = 400
    user_agent: str = "autoapply-job-agent/0.1 (personal job search; honours robots.txt)"

    # Approval policy.
    approval_ttl_hours: int = 48

    # Secrets (phases 4 and 6). Only ever read from the environment.
    anthropic_api_key: str | None = Field(default=None, alias="ANTHROPIC_API_KEY")
    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None
    dashboard_password_hash: str | None = None

    @property
    def db_url(self) -> str:
        if self.database_url:
            return self.database_url
        return f"sqlite:///{self.data_dir / 'autoapply.db'}"

    @property
    def candidate_file(self) -> Path:
        return self.data_dir / "candidate.yaml"

    @property
    def portals_file(self) -> Path:
        return Path(__file__).resolve().parent / "ats" / "portals.yaml"

    def ensure_dirs(self) -> None:
        for sub in ("", "logs", "exports"):
            (self.data_dir / sub).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
