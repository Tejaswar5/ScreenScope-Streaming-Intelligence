from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    app_name: str = "ScreenScope API"
    environment: str = "development"
    secret_key: str = "development-only-change-this-secret-key"
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'instance' / 'nci_modernized.sqlite3').as_posix()}"
    dataset_path: str = str(PROJECT_ROOT / "data" / "Netflix dataset.csv")
    upload_dir: str = str(PROJECT_ROOT / "data" / "imports")
    frontend_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    admin_emails: str = ""
    access_token_minutes: int = 720
    max_upload_bytes: int = 20 * 1024 * 1024
    max_upload_rows: int = 250_000
    ai_provider: str = "openai"
    ai_api_key: str = ""
    ai_model: str = "gpt-4o-mini"
    ai_base_url: str = "https://api.openai.com/v1"
    ai_timeout_seconds: int = 30
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def admin_email_set(self) -> set[str]:
        return {value.strip().lower() for value in self.admin_emails.split(",") if value.strip()}

    @property
    def cors_origins(self) -> list[str]:
        return [v.strip() for v in self.frontend_origins.split(",") if v.strip()]

    def validate_security(self) -> None:
        if self.environment.lower() == "production":
            if len(self.secret_key) < 32 or "change-this" in self.secret_key.lower() or "development" in self.secret_key.lower() or "generate-a-random" in self.secret_key.lower():
                raise RuntimeError("Set a unique SECRET_KEY with at least 32 non-placeholder characters in production.")

@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.validate_security()
    return settings

settings = get_settings()
