import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_FILE = os.getenv("NEUROMARKET_DB_PATH", str(BASE_DIR / "neuromarket.db"))
SECRET_KEY = os.getenv("SECRET_KEY")
TESTING = os.getenv("TESTING") == "1"
RAG_EMBEDDING_BACKEND = os.getenv("RAG_EMBEDDING_BACKEND", "local")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_TIMEOUT_SECONDS = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "20"))
GEMINI_MAX_RETRIES = 2
TOKEN_EXPIRY_HOURS = 24
MAX_IMPORT_BYTES = 1_000_000
MAX_IMPORT_ROWS = 1_000
TRUST_PROXY = os.getenv("TRUST_PROXY") == "1"
RATE_LIMITS = {"auth": (30, 60.0), "ai": (60, 60.0), "write": (60, 60.0)}

configured_origins = os.getenv(
    "CORS_ORIGINS", "http://localhost:3000,http://localhost:5173"
)
ALLOWED_ORIGINS = [origin.strip() for origin in configured_origins.split(",") if origin.strip()]
