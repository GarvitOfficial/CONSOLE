from __future__ import annotations
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from console.db import get_connection

class MemoryStore:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    def remember(self, fact: str, category: str = "general") -> Dict[str, Any]:
        now = datetime.now(timezone.utc).isoformat()
        conn = get_connection(self.db_path)
        try:
            cur = conn.execute(
                """
                INSERT INTO memory (fact, category, created_at)
                VALUES (?, ?, ?)
                """,
                (fact.strip(), category.strip().lower(), now),
            )
            conn.commit()
            return {
                "id": cur.lastrowid,
                "fact": fact.strip(),
                "category": category.strip().lower(),
                "created_at": now,
                "status": "stored",
            }
        finally:
            conn.close()

    def recall(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        tokens = set(re.findall(r"\b[a-zA-Z0-9_-]{2,}\b", query.lower()))
        conn = get_connection(self.db_path)
        try:
            cur = conn.execute("SELECT id, fact, category, created_at FROM memory ORDER BY id DESC")
            rows = [dict(r) for r in cur.fetchall()]
        finally:
            conn.close()

        if not rows:
            return []

        if not tokens:
            return rows[:limit]

        scored: List[Tuple[float, Dict[str, Any]]] = []
        for r in rows:
            fact_text = f"{r['fact']} {r['category']}".lower()
            fact_tokens = set(re.findall(r"\b[a-zA-Z0-9_-]{2,}\b", fact_text))
            intersection = tokens.intersection(fact_tokens)
            if intersection:
                score = len(intersection) / len(tokens)
                # Boost if exact substring
                if query.lower() in fact_text:
                    score += 0.5
                scored.append((score, r))

        scored.sort(key=lambda x: (x[0], x[1]["id"]), reverse=True)
        return [
            {
                "id": item["id"],
                "fact": item["fact"],
                "category": item["category"],
                "created_at": item["created_at"],
                "relevance_score": round(score, 2),
            }
            for score, item in scored[:limit]
        ]
