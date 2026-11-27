"""Environment-based application configuration."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    ENVIRONMENT = os.getenv("APP_ENV", "development").strip().lower()
    SECRET_KEY = os.getenv("SECRET_KEY") or "local-development-key-change-before-deployment"
    DATASET_PATH = os.getenv("DATASET_PATH", str(BASE_DIR / "data" / "Netflix dataset.csv"))
    JSON_SORT_KEYS = False
    DEBUG = os.getenv("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"}
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    ITEMS_PER_PAGE = 24
    MAX_ITEMS_PER_PAGE = 100
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = ENVIRONMENT == "production"
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024
    DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "instance" / "nci.sqlite3"))
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "instance" / "imports"))
    ALLOWED_UPLOAD_EXTENSIONS = {"csv", "xlsx"}
    AI_PROVIDER = os.getenv("AI_PROVIDER", "openai").strip().lower()
    AI_API_KEY = os.getenv("AI_API_KEY", "")
    AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
    AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1")
    AI_TIMEOUT_SECONDS = int(os.getenv("AI_TIMEOUT_SECONDS", "25"))

    @classmethod
    def validate(cls):
        if cls.ENVIRONMENT == "production" and (len(cls.SECRET_KEY) < 32 or cls.SECRET_KEY in {"local-development-key-change-before-deployment", "replace-with-a-long-random-secret"}):
            raise RuntimeError("Set a unique SECRET_KEY with at least 32 characters in production.")
