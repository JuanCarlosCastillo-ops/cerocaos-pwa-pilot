from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.core.config import ALLOWED_GOALS, ALLOWED_INPUT_MODES, settings

TABLES_FOR_EXPORT = [
    "users",
    "user_event_ledger",
    "messages",
    "transactions",
    "tasks",
    "notes",
    "feedback",
    "upgrade_intents",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    db_path: Path = settings.db_path
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
        conn.commit()
    finally:
        conn.close()


def _column_names(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    if column not in _column_names(conn, table):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                phone_or_alias TEXT NOT NULL,
                currency TEXT NOT NULL DEFAULT 'USD',
                main_goal TEXT NOT NULL DEFAULT 'ordenar vida diaria',
                preferred_input TEXT NOT NULL DEFAULT 'ambos',
                plan TEXT NOT NULL DEFAULT 'free',
                mode TEXT NOT NULL CHECK(mode IN ('demo', 'pilot')) DEFAULT 'pilot',
                monthly_budget REAL NOT NULL DEFAULT 250.0,
                created_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                message_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                raw_text TEXT NOT NULL,
                intent TEXT NOT NULL,
                assistant_reply TEXT NOT NULL,
                confidence REAL NOT NULL,
                source TEXT NOT NULL DEFAULT 'web',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('expense', 'income')),
                amount REAL NOT NULL,
                currency TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                source_message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS tasks (
                task_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('task', 'reminder')),
                due_hint TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                source_message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS notes (
                note_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                source_message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS user_event_ledger (
                event_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                source TEXT NOT NULL DEFAULT 'web',
                created_at TEXT NOT NULL,
                metadata TEXT NOT NULL DEFAULT '{}',
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS feedback (
                feedback_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                perceived_usefulness INTEGER NOT NULL CHECK(perceived_usefulness BETWEEN 1 AND 5),
                ease_of_use INTEGER NOT NULL CHECK(ease_of_use BETWEEN 1 AND 5),
                would_use_whatsapp INTEGER NOT NULL CHECK(would_use_whatsapp IN (0, 1)),
                would_pay_299 INTEGER NOT NULL CHECK(would_pay_299 IN (0, 1)),
                most_useful TEXT NOT NULL,
                missing TEXT NOT NULL,
                abandonment_reason TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS upgrade_intents (
                upgrade_intent_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                plan_selected TEXT NOT NULL,
                price_shown REAL NOT NULL,
                source TEXT NOT NULL DEFAULT 'web',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            """
        )
        # Lightweight migration for users created by earlier cuts.
        _add_column_if_missing(conn, "users", "preferred_input", "TEXT NOT NULL DEFAULT 'ambos'")
        _ensure_demo_user(conn)


def _ensure_demo_user(conn: sqlite3.Connection) -> None:
    now = utc_now()
    conn.execute(
        """
        INSERT OR IGNORE INTO users(
            user_id, display_name, phone_or_alias, currency, main_goal, preferred_input, plan, mode,
            monthly_budget, created_at, last_active_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            settings.default_user_id,
            "Usuario Demo",
            "demo",
            settings.default_currency,
            "ordenar vida diaria",
            "ambos",
            "free",
            "demo",
            250.0,
            now,
            now,
        ),
    )


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(query, params).fetchone()
        return dict(row) if row else None


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def execute(query: str, params: tuple[Any, ...] = ()) -> int:
    with get_conn() as conn:
        cur = conn.execute(query, params)
        return int(cur.lastrowid or 0)


def execute_write(query: str, params: tuple[Any, ...] = ()) -> None:
    with get_conn() as conn:
        conn.execute(query, params)


def create_user(
    display_name: str,
    phone_or_alias: str,
    currency: str = "USD",
    main_goal: str = "ordenar vida diaria",
    plan: str = "free",
    mode: str = "pilot",
    monthly_budget: float = 250.0,
    user_id: str | None = None,
    preferred_input: str = "ambos",
) -> dict[str, Any]:
    if main_goal not in ALLOWED_GOALS:
        raise ValueError(f"main_goal inválido. Usa uno de: {', '.join(ALLOWED_GOALS)}")
    if mode not in {"demo", "pilot"}:
        raise ValueError("mode debe ser demo o pilot")
    if preferred_input not in ALLOWED_INPUT_MODES:
        raise ValueError(f"preferred_input inválido. Usa uno de: {', '.join(ALLOWED_INPUT_MODES)}")

    uid = user_id or new_id("usr")
    now = utc_now()
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO users(
                user_id, display_name, phone_or_alias, currency, main_goal, preferred_input, plan, mode,
                monthly_budget, created_at, last_active_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid, display_name.strip(), phone_or_alias.strip(), currency.upper(), main_goal, preferred_input,
                plan, mode, float(monthly_budget), now, now
            ),
        )
    log_event(uid, "user_created", source="onboarding", metadata={"mode": mode, "main_goal": main_goal, "preferred_input": preferred_input})
    return get_user(uid) or {}


def get_user(user_id: str) -> dict[str, Any] | None:
    return fetch_one("SELECT * FROM users WHERE user_id = ?", (user_id,))


def list_users(mode: str | None = None) -> list[dict[str, Any]]:
    if mode:
        return fetch_all("SELECT * FROM users WHERE mode = ? ORDER BY created_at DESC", (mode,))
    return fetch_all("SELECT * FROM users ORDER BY created_at DESC")


def touch_user(user_id: str) -> None:
    execute_write("UPDATE users SET last_active_at = ? WHERE user_id = ?", (utc_now(), user_id))


def require_user(user_id: str | None, fallback_to_demo: bool = True) -> dict[str, Any]:
    uid = user_id or (settings.default_user_id if fallback_to_demo else "")
    user = get_user(uid)
    if not user:
        if fallback_to_demo:
            init_db()
            user = get_user(settings.default_user_id)
        if not user:
            raise ValueError(f"Usuario no existe: {uid}")
    return user


def log_event(user_id: str, event_type: str, source: str = "web", metadata: dict[str, Any] | None = None) -> str:
    event_id = new_id("evt")
    execute_write(
        """
        INSERT INTO user_event_ledger(event_id, user_id, event_type, source, created_at, metadata)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (event_id, user_id, event_type, source, utc_now(), json.dumps(metadata or {}, ensure_ascii=False)),
    )
    touch_user(user_id)
    return event_id


def reset_demo_data(user_id: str | None = None) -> None:
    init_db()
    if user_id:
        demo_users = [row["user_id"] for row in fetch_all("SELECT user_id FROM users WHERE mode = 'demo' AND user_id = ?", (user_id,))]
    else:
        demo_users = [row["user_id"] for row in fetch_all("SELECT user_id FROM users WHERE mode = 'demo'")]
    with get_conn() as conn:
        for uid in demo_users:
            conn.execute("DELETE FROM users WHERE user_id = ? AND mode = 'demo'", (uid,))
        _ensure_demo_user(conn)


def reset_all_data() -> None:
    init_db()
    with get_conn() as conn:
        for table in reversed(TABLES_FOR_EXPORT):
            conn.execute(f"DELETE FROM {table}")
        _ensure_demo_user(conn)
