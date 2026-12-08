import logging
import sqlite3
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from werkzeug.security import check_password_hash  # noqa: F401  (re-exported for tests)

from . import config, db
from .llm import _client, gemini_client  # noqa: F401  (gemini_client re-exported for tests)
from .routers import ai, analytics, auth, campaigns, history, rag
from .security import test_mode_enabled
from .rate_limit import _rate_buckets  # noqa: F401  (re-exported for tests)

logger = logging.getLogger("neuromarket")

# Compatibility aliases for existing integrations and test fixtures.
DB_FILE = config.DB_FILE
SECRET_KEY = config.SECRET_KEY
TESTING = config.TESTING
GEMINI_MODEL = config.GEMINI_MODEL
GEMINI_TIMEOUT_SECONDS = config.GEMINI_TIMEOUT_SECONDS
TRUST_PROXY = config.TRUST_PROXY
RATE_LIMITS = config.RATE_LIMITS
_INITIAL_DB_FILE = DB_FILE
_INITIAL_SECRET_KEY = SECRET_KEY
_INITIAL_TESTING = TESTING
_INITIAL_TRUST_PROXY = TRUST_PROXY


def init_db() -> None:
    if DB_FILE != _INITIAL_DB_FILE:
        config.DB_FILE = DB_FILE
    db.init_db()


def get_connection():
    if DB_FILE != _INITIAL_DB_FILE:
        config.DB_FILE = DB_FILE
    return db.get_connection()


def _request_id(request: Request) -> str:
    return request.headers.get("X-Request-ID") or str(uuid.uuid4())


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = _request_id(request)
        request.state.request_id = request_id
        try:
            response = await call_next(request)
            logger.info(
                "request_complete request_id=%s method=%s path=%s status=%s",
                request_id,
                request.method,
                request.url.path,
                response.status_code,
            )
        except Exception:
            logger.exception(
                "request_failed request_id=%s method=%s path=%s",
                request_id,
                request.method,
                request.url.path,
            )
            raise
        response.headers["X-Request-ID"] = request_id
        return response


@asynccontextmanager
async def lifespan(_: FastAPI):
    if DB_FILE != _INITIAL_DB_FILE:
        config.DB_FILE = DB_FILE
    effective_secret = SECRET_KEY if SECRET_KEY != _INITIAL_SECRET_KEY else config.SECRET_KEY
    if not effective_secret and not test_mode_enabled():
        raise RuntimeError("SECRET_KEY must be configured outside test mode")
    db.init_db()
    yield


app = FastAPI(
    title="NeuroMarket — AI-Powered Marketing Intelligence & Decision Support Platform",
    lifespan=lifespan,
)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root() -> dict[str, str]:
    return {"status": "NeuroMarket API is running on http://127.0.0.1:8000"}


@app.get("/api/health")
def health() -> dict[str, object]:
    database_ok = True
    try:
        if DB_FILE != _INITIAL_DB_FILE:
            config.DB_FILE = DB_FILE
        with db.get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
    except sqlite3.Error:
        database_ok = False
    key_configured = _client() is not None
    return {
        "status": "ok" if database_ok and key_configured else "degraded",
        "database": database_ok,
        "gemini_configured": key_configured,
    }


app.include_router(auth.router)
app.include_router(campaigns.router)
app.include_router(analytics.router)
app.include_router(ai.router)
app.include_router(history.router)
app.include_router(rag.router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
