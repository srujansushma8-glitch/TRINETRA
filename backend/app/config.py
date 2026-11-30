import os
import secrets
from pathlib import Path
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# Load .env from project root or backend directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT / "backend" / ".env")


def _csv_env(name: str, default: str) -> list[str]:
    value = os.getenv(name, default)
    return [item.strip() for item in value.split(",") if item.strip()]


def _resolve_db_url(url: str) -> str:
    # If SQLite relative path like sqlite:///./trinetra.db, resolve to canonical absolute path
    if url.startswith("sqlite:///./") or url.startswith("sqlite:////./"):
        rel_path = url.split("sqlite:///", 1)[1].lstrip("./")
        abs_path = (PROJECT_ROOT / "backend" / rel_path).resolve()
        return f"sqlite:///{abs_path}"
    return url


class Settings(BaseModel):
    PROJECT_NAME: str = os.getenv(
        "PROJECT_NAME",
        "TRINETRA — AI-Powered Criminal Network Intelligence Platform",
    )
    API_V1_STR: str = os.getenv("API_V1_STR", "/api")
    # Set SECRET_KEY in .env for a stable key across restarts. Ephemeral key generated as fallback.
    SECRET_KEY: str = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))
    DATABASE_URL: str = _resolve_db_url(os.getenv("DATABASE_URL", "sqlite:///./trinetra.db"))
    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
    UPLOAD_DIR: str = os.getenv(
        "UPLOAD_DIR",
        str((PROJECT_ROOT / "backend" / "uploads").resolve()),
    )
    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))
    ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: _csv_env(
            "ALLOWED_ORIGINS",
            "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500",
        )
    )


settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
