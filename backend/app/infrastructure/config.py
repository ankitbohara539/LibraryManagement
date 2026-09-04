from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "The Card Catalog"
    api_prefix: str = "/api/v1"
    database_url: str = "mysql+pymysql://catalog:catalog@mysql:3306/card_catalog"
    test_database_url: str = "sqlite+pysqlite:///:memory:"
    jwt_secret: str = Field(default="change-me-in-production")
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 14
    frontend_url: str = "http://localhost:5173"
    admin_name: str = "Admin Librarian"
    admin_email: str = "admin@example.com"
    admin_password: str | None = None
    book_crossing_dir: str = "book_crossing"
    book_crossing_user_id_offset: int = 1_000_000
    upload_dir: str = "uploads"
    max_profile_image_bytes: int = 2 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
