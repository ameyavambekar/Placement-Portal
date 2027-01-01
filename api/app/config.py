"""Settings, read from environment variables (or api/.env on a developer's computer)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

API_DIR = Path(__file__).resolve().parent.parent

HOUR = 60 * 60


@dataclass(frozen=True)
class Settings:
    environment: str  # "development", "test" or "production"
    database_url: str  # a local file path, or a libsql:// address for TursoDB
    database_token: str
    website_url: str
    email_backend: str  # "outbox" (files on disk) or "smtp"
    email_from: str
    outbox_dir: Path
    smtp_host: str
    smtp_port: int
    smtp_username: str
    smtp_password: str
    session_seconds: int = 24 * HOUR
    confirm_link_seconds: int = 24 * HOUR
    reset_link_seconds: int = HOUR

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def uses_turso(self) -> bool:
        return "://" in self.database_url


def load_settings() -> Settings:
    load_dotenv(API_DIR / ".env")
    env = os.environ.get
    settings = Settings(
        environment=env("APP_ENV", "development"),
        database_url=env("TURSO_DATABASE_URL") or str(API_DIR / "data" / "portal.db"),
        database_token=env("TURSO_AUTH_TOKEN", ""),
        website_url=env("WEBSITE_URL", "http://localhost:3000").rstrip("/"),
        email_backend=env("EMAIL_BACKEND", "outbox"),
        email_from=env("EMAIL_FROM", "Placement Portal <no-reply@example.com>"),
        outbox_dir=Path(env("OUTBOX_DIR") or API_DIR / "outbox"),
        smtp_host=env("SMTP_HOST", ""),
        smtp_port=int(env("SMTP_PORT") or 587),
        smtp_username=env("SMTP_USERNAME", ""),
        smtp_password=env("SMTP_PASSWORD", ""),
    )
    check(settings)
    return settings


def check(settings: Settings) -> None:
    """Refuse to start with settings that are incomplete or unsafe."""
    problems = []
    if settings.environment not in ("development", "test", "production"):
        problems.append("APP_ENV must be development, test or production.")
    if settings.email_backend not in ("outbox", "smtp"):
        problems.append("EMAIL_BACKEND must be outbox or smtp.")
    if settings.email_backend == "smtp" and not settings.smtp_host:
        problems.append("SMTP_HOST is needed when EMAIL_BACKEND is smtp.")
    if settings.uses_turso and not settings.database_token:
        problems.append("TURSO_AUTH_TOKEN is needed for a remote database.")
    if settings.environment == "test" and settings.uses_turso:
        problems.append("Tests must use a local database file, never TursoDB.")
    if settings.is_production:
        if not settings.uses_turso:
            problems.append("TURSO_DATABASE_URL must point to TursoDB in production.")
        if settings.email_backend != "smtp":
            problems.append("EMAIL_BACKEND must be smtp in production.")
        if not settings.website_url.startswith("https://"):
            problems.append("WEBSITE_URL must start with https:// in production.")
    if problems:
        raise RuntimeError("Check the API settings: " + " ".join(problems))
