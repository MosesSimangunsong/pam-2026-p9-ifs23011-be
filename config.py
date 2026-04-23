import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # ── Server ────────────────────────────────────────────────────────────────
    # PERBAIKAN: Baca PORT utama server, fallback ke APP_PORT, lalu default 5000
    PORT        = int(os.environ.get("PORT", os.environ.get("APP_PORT", 5000)))

    # ── Database ──────────────────────────────────────────────────────────────
    DB_HOST     = os.getenv("DB_HOST", "localhost")
    DB_PORT     = int(os.getenv("DB_PORT", 5432))
    DB_NAME     = os.getenv("DB_NAME", "mood_ai_db")
    DB_USER     = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")

    # ── JWT ───────────────────────────────────────────────────────────────────
    JWT_SECRET_KEY   = os.getenv("JWT_SECRET_KEY", "dev-secret-change-in-prod")
    JWT_ALGORITHM    = "HS256"
    JWT_EXPIRY_HOURS = 24

    # ── Gemini ────────────────────────────────────────────────────────────────
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    # ── Default user ──────────────────────────────────────────────────────────
    DEFAULT_USERNAME = os.getenv("DEFAULT_USERNAME", "admin")
    DEFAULT_PASSWORD = os.getenv("DEFAULT_PASSWORD", "admin123")

    # ── Pagination ────────────────────────────────────────────────────────────
    DEFAULT_PER_PAGE = 10
    MAX_PER_PAGE     = 50