from __future__ import annotations
import json
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from console.db import get_connection

class AuditStore:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    def _conn(self) -> sqlite3.Connection:
        return get_connection(self.db_path)

    def log(
        self,
        execution_id: str,
        tool: str,
        args: Dict[str, Any],
        result_summary: str,
        status: str,
        latency_ms: float,
        approver: Optional[str] = None,
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._conn()
        try:
            cur = conn.execute(
                """
                INSERT INTO audit_logs (
                    execution_id, tool, args_json, result_summary,
                    status, latency_ms, timestamp, approver
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    execution_id,
                    tool,
                    json.dumps(args, default=str),
                    result_summary,
                    status,
                    round(latency_ms, 2),
                    now,
                    approver,
                ),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def get_trace(self, execution_id: str) -> List[Dict[str, Any]]:
        conn = self._conn()
        try:
            cur = conn.execute(
                """
                SELECT id, execution_id, tool, args_json, result_summary,
                       status, latency_ms, timestamp, approver
                FROM audit_logs
                WHERE execution_id = ?
                ORDER BY id ASC
                """,
                (execution_id,),
            )
            rows = cur.fetchall()
            results = []
            for r in rows:
                item = dict(r)
                try:
                    item["args"] = json.loads(item.pop("args_json"))
                except Exception:
                    item["args"] = {}
                results.append(item)
            return results
        finally:
            conn.close()

    def get_recent_logs(self, limit: int = 50) -> List[Dict[str, Any]]:
        conn = self._conn()
        try:
            cur = conn.execute(
                """
                SELECT id, execution_id, tool, args_json, result_summary,
                       status, latency_ms, timestamp, approver
                FROM audit_logs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            )
            rows = cur.fetchall()
            results = []
            for r in rows:
                item = dict(r)
                try:
                    item["args"] = json.loads(item.pop("args_json"))
                except Exception:
                    item["args"] = {}
                results.append(item)
            return results
        finally:
            conn.close()

    def save_pending_action(
        self, execution_id: str, tool: str, args: Dict[str, Any], reason: str
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._conn()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO pending_actions (
                    execution_id, tool, args_json, reason, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'pending', ?, ?)
                """,
                (execution_id, tool, json.dumps(args, default=str), reason, now, now),
            )
            conn.commit()
        finally:
            conn.close()

    def get_pending_action(self, execution_id: str) -> Optional[Dict[str, Any]]:
        conn = self._conn()
        try:
            cur = conn.execute(
                """
                SELECT execution_id, tool, args_json, reason, status, created_at, updated_at
                FROM pending_actions
                WHERE execution_id = ?
                """,
                (execution_id,),
            )
            row = cur.fetchone()
            if not row:
                return None
            item = dict(row)
            item["args"] = json.loads(item.pop("args_json"))
            return item
        finally:
            conn.close()

    def update_pending_status(self, execution_id: str, status: str) -> None:
        now = datetime.now(timezone.utc).isoformat()
        conn = self._conn()
        try:
            conn.execute(
                """
                UPDATE pending_actions
                SET status = ?, updated_at = ?
                WHERE execution_id = ?
                """,
                (status, now, execution_id),
            )
            conn.commit()
        finally:
            conn.close()

    def list_pending(self) -> List[Dict[str, Any]]:
        conn = self._conn()
        try:
            cur = conn.execute(
                """
                SELECT execution_id, tool, args_json, reason, status, created_at, updated_at
                FROM pending_actions
                WHERE status = 'pending'
                ORDER BY created_at ASC
                """
            )
            rows = cur.fetchall()
            results = []
            for r in rows:
                item = dict(r)
                item["args"] = json.loads(item.pop("args_json"))
                results.append(item)
            return results
        finally:
            conn.close()
