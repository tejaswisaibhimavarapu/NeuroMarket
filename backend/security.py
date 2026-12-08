import sys
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config


def _settings() -> tuple[str | None, bool]:
    main = sys.modules.get("backend.main")
    if main is not None:
        secret = config.SECRET_KEY
        testing = config.TESTING
        if getattr(main, "SECRET_KEY", secret) != getattr(main, "_INITIAL_SECRET_KEY", secret):
            secret = main.SECRET_KEY
        if getattr(main, "TESTING", testing) != getattr(main, "_INITIAL_TESTING", testing):
            testing = main.TESTING
        return secret, testing
    return config.SECRET_KEY, config.TESTING


def test_mode_enabled() -> bool:
    secret, testing = _settings()
    return testing and bool(__import__("os").getenv("PYTEST_CURRENT_TEST"))


def signing_key() -> str:
    secret, _ = _settings()
    if secret:
        return secret
    if test_mode_enabled():
        return "test-only-secret"
    raise HTTPException(status_code=503, detail="Authentication is not configured")


def create_token(user_id: int, username: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(hours=config.TOKEN_EXPIRY_HOURS)
    return jwt.encode({"sub": str(user_id), "username": username, "exp": expires}, signing_key(), algorithm="HS256")


_bearer = HTTPBearer(auto_error=False)


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    try:
        payload = jwt.decode(credentials.credentials, signing_key(), algorithms=["HS256"])
        return {"id": int(payload["sub"]), "username": str(payload["username"])}
    except HTTPException:
        raise
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})


get_current_user = current_user
