import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

from .. import db
from ..analytics import seed_demo_campaigns
from ..rate_limit import rate_limit
from ..schemas import TokenResponse, UserAuth
from ..security import create_token, signing_key

router = APIRouter()


def token_response(user_id: int, username: str) -> TokenResponse:
    return TokenResponse(access_token=create_token(user_id, username), username=username)


@router.post("/api/signup", response_model=TokenResponse, dependencies=[Depends(rate_limit("auth"))])
def signup(user: UserAuth) -> TokenResponse:
    signing_key()
    try:
        with db._db_lock, db.get_connection() as connection:
            cursor = connection.execute(
                "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
                (user.username, generate_password_hash(user.password), db.utc_now()),
            )
            user_id = int(cursor.lastrowid)
            seed_demo_campaigns(connection, user_id)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=400, detail="Username already exists.") from exc
    return token_response(user_id, user.username)


@router.post("/api/login", response_model=TokenResponse, dependencies=[Depends(rate_limit("auth"))])
def login(user: UserAuth) -> TokenResponse:
    signing_key()
    with db._db_lock, db.get_connection() as connection:
        record = connection.execute("SELECT id, username, password_hash FROM users WHERE username = ?", (user.username,)).fetchone()
    if record is None or not check_password_hash(record["password_hash"], user.password):
        raise HTTPException(status_code=401, detail="Invalid username or password.")
    return token_response(int(record["id"]), record["username"])
