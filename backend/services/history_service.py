import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from ml.config import DB_PATH


class HistoryService:
    """SQLite repository for storing and querying vehicle classification history."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS predictions_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    filename TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    mode_used TEXT NOT NULL,
                    method TEXT NOT NULL,
                    min_clip_conf REAL NOT NULL,
                    processing_time_ms REAL NOT NULL,
                    total_vehicles INTEGER NOT NULL,
                    valid_vehicles INTEGER NOT NULL,
                    uncertain_vehicles INTEGER NOT NULL,
                    class_counts_json TEXT NOT NULL,
                    thumbnail_base64 TEXT NOT NULL,
                    result_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def save_record(
        self,
        filename: str,
        mode_used: str,
        method: str,
        min_clip_conf: float,
        processing_time_ms: float,
        total_vehicles: int,
        valid_vehicles: int,
        uncertain_vehicles: int,
        class_counts: Dict[str, int],
        thumbnail_base64: str,
        full_result: Dict[str, Any],
    ) -> int:
        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO predictions_history (
                    filename, created_at, mode_used, method, min_clip_conf,
                    processing_time_ms, total_vehicles, valid_vehicles,
                    uncertain_vehicles, class_counts_json, thumbnail_base64, result_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    filename,
                    created_at,
                    mode_used,
                    method,
                    min_clip_conf,
                    processing_time_ms,
                    total_vehicles,
                    valid_vehicles,
                    uncertain_vehicles,
                    json.dumps(class_counts, ensure_ascii=False),
                    thumbnail_base64,
                    json.dumps(full_result, ensure_ascii=False),
                ),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def list_records(self, limit: int = 30) -> Dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, filename, created_at, mode_used, method, min_clip_conf,
                       processing_time_ms, total_vehicles, valid_vehicles,
                       uncertain_vehicles, class_counts_json, thumbnail_base64
                FROM predictions_history
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            all_counts_rows = conn.execute(
                "SELECT class_counts_json FROM predictions_history"
            ).fetchall()

        aggregate: Dict[str, int] = {}
        for r in all_counts_rows:
            counts = json.loads(r["class_counts_json"])
            for cls, cnt in counts.items():
                aggregate[cls] = aggregate.get(cls, 0) + int(cnt)

        items: List[Dict[str, Any]] = []
        for r in rows:
            items.append(
                {
                    "id": r["id"],
                    "filename": r["filename"],
                    "created_at": r["created_at"],
                    "mode_used": r["mode_used"],
                    "method": r["method"],
                    "min_clip_conf": r["min_clip_conf"],
                    "processing_time_ms": r["processing_time_ms"],
                    "total_vehicles": r["total_vehicles"],
                    "valid_vehicles": r["valid_vehicles"],
                    "uncertain_vehicles": r["uncertain_vehicles"],
                    "class_counts": json.loads(r["class_counts_json"]),
                    "thumbnail_base64": r["thumbnail_base64"],
                }
            )

        return {
            "total_records": len(all_counts_rows),
            "aggregate_class_counts": aggregate,
            "items": items,
        }

    def get_record_detail(self, record_id: int) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, result_json FROM predictions_history WHERE id = ?",
                (record_id,),
            ).fetchone()
        if not row:
            return None
        payload = json.loads(row["result_json"])
        payload["history_id"] = row["id"]
        return payload

    def delete_record(self, record_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "DELETE FROM predictions_history WHERE id = ?", (record_id,)
            )
            conn.commit()
            return cursor.rowcount > 0
