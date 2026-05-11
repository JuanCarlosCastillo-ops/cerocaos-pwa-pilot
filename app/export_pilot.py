from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app import db

EXPORT_TABLES = {
    "users": "SELECT * FROM users WHERE mode = 'pilot' ORDER BY created_at",
    "events": """
        SELECT e.* FROM user_event_ledger e
        JOIN users u ON u.user_id = e.user_id
        WHERE u.mode = 'pilot'
        ORDER BY e.created_at
    """,
    "messages": """
        SELECT m.* FROM messages m
        JOIN users u ON u.user_id = m.user_id
        WHERE u.mode = 'pilot'
        ORDER BY m.created_at
    """,
    "transactions": """
        SELECT t.* FROM transactions t
        JOIN users u ON u.user_id = t.user_id
        WHERE u.mode = 'pilot'
        ORDER BY t.created_at
    """,
    "tasks": """
        SELECT t.* FROM tasks t
        JOIN users u ON u.user_id = t.user_id
        WHERE u.mode = 'pilot'
        ORDER BY t.created_at
    """,
    "notes": """
        SELECT n.* FROM notes n
        JOIN users u ON u.user_id = n.user_id
        WHERE u.mode = 'pilot'
        ORDER BY n.created_at
    """,
    "feedback": """
        SELECT f.* FROM feedback f
        JOIN users u ON u.user_id = f.user_id
        WHERE u.mode = 'pilot'
        ORDER BY f.created_at
    """,
    "upgrade_intents": """
        SELECT ui.* FROM upgrade_intents ui
        JOIN users u ON u.user_id = ui.user_id
        WHERE u.mode = 'pilot'
        ORDER BY ui.created_at
    """,
}


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = sorted({key for row in rows for key in row.keys()})
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_json(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def export_pilot(base_dir: str | Path = "exports") -> Path:
    db.init_db()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    export_dir = Path(base_dir) / f"pilot_{timestamp}"
    export_dir.mkdir(parents=True, exist_ok=True)

    manifest: dict[str, Any] = {"created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "tables": {}}
    for name, query in EXPORT_TABLES.items():
        rows = db.fetch_all(query)
        _write_csv(export_dir / f"{name}.csv", rows)
        _write_json(export_dir / f"{name}.json", rows)
        manifest["tables"][name] = len(rows)

    _write_json(export_dir / "manifest.json", [manifest])
    print(f"Export generado en: {export_dir}")
    return export_dir


if __name__ == "__main__":
    export_pilot()
