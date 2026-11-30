import os
import secrets
from pathlib import Path
from typing import Optional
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
    # Handle Render-style postgres:// to postgresql://
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    # If SQLite relative path like sqlite:///./trinetra.db, resolve to canonical absolute path
    if url.startswith("sqlite:///./") or url.startswith("sqlite:////./"):
        rel_path = url.split("sqlite:///", 1)[1].lstrip("./")
        abs_path = (PROJECT_ROOT / "backend" / rel_path).resolve()
        return f"sqlite:///{abs_path}"
    return url


class Settings(BaseModel):
    PROJECT_NAME: str = os.getenv(
        "PROJECT_NAME",
        "TRINETRA — AI-Powered Forensic Intelligence Platform",
    )
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    API_V1_STR: str = os.getenv("API_V1_STR", "/api")
    SECRET_KEY: str = os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)
    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))
    DATABASE_URL: str = _resolve_db_url(os.getenv("DATABASE_URL", "sqlite:///./trinetra.db"))
    
    # Database Connection Pool Settings (PostgreSQL on Render)
    DB_POOL_SIZE: int = int(os.getenv("DB_POOL_SIZE", "10"))
    DB_MAX_OVERFLOW: int = int(os.getenv("DB_MAX_OVERFLOW", "20"))
    DB_POOL_TIMEOUT: int = int(os.getenv("DB_POOL_TIMEOUT", "30"))
    DB_POOL_PRE_PING: bool = os.getenv("DB_POOL_PRE_PING", "true").lower() in ("true", "1")

    # Registration Policy (Strictly disabled in production by default)
    ENABLE_PUBLIC_REGISTRATION: bool = os.getenv(
        "ENABLE_PUBLIC_REGISTRATION",
        "false" if os.getenv("ENVIRONMENT") == "production" else "true"
    ).lower() in ("true", "1")

    # Private Evidence Storage Configuration
    STORAGE_BACKEND: str = os.getenv("STORAGE_BACKEND", "local")  # "local" | "s3"
    UPLOAD_DIR: str = os.getenv(
        "UPLOAD_DIR",
        str((PROJECT_ROOT / "backend" / "uploads_secure").resolve()),
    )
    STORAGE_S3_BUCKET: str = os.getenv("STORAGE_S3_BUCKET", "")
    STORAGE_S3_REGION: str = os.getenv("STORAGE_S3_REGION", "ap-south-1")
    STORAGE_S3_ENDPOINT_URL: Optional[str] = os.getenv("STORAGE_S3_ENDPOINT_URL", None)
    STORAGE_S3_ACCESS_KEY_ID: Optional[str] = os.getenv("STORAGE_S3_ACCESS_KEY_ID", None)
    STORAGE_S3_SECRET_ACCESS_KEY: Optional[str] = os.getenv("STORAGE_S3_SECRET_ACCESS_KEY", None)

    MAX_UPLOAD_SIZE: int = int(os.getenv("MAX_UPLOAD_SIZE", str(10 * 1024 * 1024)))
    ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: _csv_env(
            "ALLOWED_ORIGINS",
            "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500,https://trinetra.vercel.app",
        )
    )

    NEO4J_URI: str = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")


settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
