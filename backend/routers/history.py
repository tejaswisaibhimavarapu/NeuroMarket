import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException

from .. import db
from ..security import get_current_user

router = APIRouter()


@router.get("/api/history")
def history(user: Annotated[dict[str, Any], Depends(get_current_user)], limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
    if limit < 1 or limit > 1000 or offset < 0:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 1000 and offset must be non-negative")
    with db._db_lock, db.get_connection() as connection:
        rows = connection.execute(
            "SELECT endpoint, result_json, created_at FROM history WHERE user_id = ? ORDER BY id DESC LIMIT ? OFFSET ?",
            (user["id"], limit, offset),
        ).fetchall()
    return [{"endpoint": row["endpoint"], "result": json.loads(row["result_json"]), "created_at": row["created_at"]} for row in rows]
