import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any

from . import config
from .analytics import CampaignScope, migrate_campaigns

_db_lock = threading.RLock()


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(config.DB_FILE, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db() -> None:
    with _db_lock, get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                endpoint TEXT NOT NULL,
                result_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_history_user_id ON history(user_id);

            CREATE TABLE IF NOT EXISTS document_indexes (
                user_id INTEGER PRIMARY KEY,
                backend TEXT NOT NULL,
                model TEXT NOT NULL,
                dimension INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_documents_user_id ON documents(user_id);

            CREATE TABLE IF NOT EXISTS document_chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                document_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (document_id) REFERENCES documents(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_chunks_document_id ON document_chunks(document_id);
            CREATE INDEX IF NOT EXISTS idx_chunks_user_id ON document_chunks(user_id);
            """
        )
        connection.execute("BEGIN IMMEDIATE")
        migrate_campaigns(connection)


def save_history(user_id: int, endpoint: str, result: Any) -> None:
    with _db_lock, get_connection() as connection:
        connection.execute(
            "INSERT INTO history (user_id, endpoint, result_json, created_at) VALUES (?, ?, ?, ?)",
            (user_id, endpoint, result.model_dump_json(), datetime.now(timezone.utc).isoformat()),
        )


def get_campaign_rows(
    user_id: int,
    scope: CampaignScope | None = None,
    limit: int = -1,
    offset: int = 0,
) -> list[sqlite3.Row]:
    query = "SELECT * FROM campaigns WHERE user_id = ?"
    params = [user_id]
    if scope is not None:
        query += " AND is_synthetic = ?"
        params.append(int(scope == "demo"))
    with _db_lock, get_connection() as connection:
        return connection.execute(
            query + " ORDER BY id DESC LIMIT ? OFFSET ?", (*params, limit, offset)
        ).fetchall()


def get_summary(
    user_id: int,
    start_date: str | None = None,
    end_date: str | None = None,
    channel: str | None = None,
    category: str | None = None,
    scope: CampaignScope | None = None,
) -> dict[str, Any]:
    from .analytics import calculate_summary, filter_rows

    filtered = filter_rows(
        get_campaign_rows(user_id, scope),
        start_date=start_date,
        end_date=end_date,
        channel=channel,
        category=category,
    )
    return calculate_summary(filtered)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def dumps(value: Any) -> str:
    return json.dumps(value, sort_keys=True)
