from __future__ import annotations
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from console.db import get_connection

class SessionTracker:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path
        self.session_start = time.time()
        self.in_memory_call_counts: Dict[str, int] = defaultdict(int)

    def record_call(self, tool_name: str) -> None:
        self.in_memory_call_counts[tool_name] += 1

    def get_session_context(self) -> Dict[str, Any]:
        uptime_seconds = round(time.time() - self.session_start, 2)
        conn = get_connection(self.db_path)
        last_actions = []
        pending_count = 0
        db_tool_counts: Dict[str, int] = defaultdict(int)

        try:
            # 1. Fetch recent audit logs for last actions
            cur = conn.execute(
                """
                SELECT execution_id, tool, status, result_summary, latency_ms, timestamp
                FROM audit_logs
                ORDER BY id DESC
                LIMIT 5
                """
            )
            for r in cur.fetchall():
                last_actions.append(dict(r))

            # 2. Count audit records per tool
            cur = conn.execute(
                """
                SELECT tool, COUNT(*) as cnt
                FROM audit_logs
                GROUP BY tool
                """
            )
            for r in cur.fetchall():
                db_tool_counts[r["tool"]] = r["cnt"]

            # 3. Pending approvals count
            cur = conn.execute("SELECT COUNT(*) as pending_cnt FROM pending_actions WHERE status = 'pending'")
            row = cur.fetchone()
            pending_count = row["pending_cnt"] if row else 0

        except Exception:
            pass
        finally:
            conn.close()

        # Merge in-memory and db counts
        merged_counts = dict(db_tool_counts)
        for t, c in self.in_memory_call_counts.items():
            if t not in merged_counts:
                merged_counts[t] = c

        total_calls = sum(merged_counts.values())

        return {
            "session_uptime_seconds": uptime_seconds,
            "total_tool_calls": total_calls,
            "tool_call_counts": merged_counts,
            "last_actions": last_actions,
            "pending_approvals_count": pending_count,
            "system_health": "degraded" if pending_count > 0 else "nominal",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
