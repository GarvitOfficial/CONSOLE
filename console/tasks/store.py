from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from console.db import get_connection

VALID_PRIORITIES = {"low", "medium", "high", "critical"}
VALID_STATUSES = {"pending", "in_progress", "completed", "cancelled"}

class TaskStore:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    def create_task(self, title: str, priority: str = "medium") -> Dict[str, Any]:
        prio = priority.strip().lower()
        if prio not in VALID_PRIORITIES:
            prio = "medium"

        now = datetime.now(timezone.utc).isoformat()
        conn = get_connection(self.db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO tasks (title, priority, status, created_at, updated_at)
                VALUES (?, ?, 'pending', ?, ?)
                """,
                (title.strip(), prio, now, now),
            )
            conn.commit()
            task_id = cur.lastrowid
            return {
                "id": task_id,
                "title": title.strip(),
                "priority": prio,
                "status": "pending",
                "created_at": now,
                "updated_at": now,
            }
        finally:
            conn.close()

    def list_tasks(self, filter_query: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            query = "SELECT id, title, priority, status, created_at, updated_at FROM tasks"
            params: List[Any] = []

            if filter_query:
                clean_filter = filter_query.strip().lower()
                if clean_filter in VALID_STATUSES:
                    query += " WHERE status = ?"
                    params.append(clean_filter)
                elif clean_filter in VALID_PRIORITIES:
                    query += " WHERE priority = ?"
                    params.append(clean_filter)
                else:
                    query += " WHERE title LIKE ? OR status LIKE ? OR priority LIKE ?"
                    like_pat = f"%{clean_filter}%"
                    params.extend([like_pat, like_pat, like_pat])

            query += " ORDER BY CASE priority WHEN 'critical' THEN 1 WHEN 'high' THEN 2 WHEN 'medium' THEN 3 ELSE 4 END, id DESC"
            cur = conn.execute(query, params)
            return [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

    def update_task_status(self, task_id: int, status: str) -> Optional[Dict[str, Any]]:
        st = status.strip().lower()
        if st not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{status}'. Must be one of {VALID_STATUSES}")

        now = datetime.now(timezone.utc).isoformat()
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                """
                UPDATE tasks
                SET status = ?, updated_at = ?
                WHERE id = ?
                """,
                (st, now, task_id),
            )
            conn.commit()
            cur = conn.execute(
                "SELECT id, title, priority, status, created_at, updated_at FROM tasks WHERE id = ?",
                (task_id,),
            )
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
