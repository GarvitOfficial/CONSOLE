from __future__ import annotations
import re
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from console.db import get_connection

LOG_REGEX_PATTERNS = [
    # 2026-10-23T11:45:12.123Z [ERROR] payment-service: Database timeout (latency=5021ms)
    re.compile(
        r"^(?P<timestamp>\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)\s+"
        r"(?:\[(?P<level>[A-Z]+)\]|(?P<level2>[A-Z]+))\s+"
        r"(?:\[?(?P<service>[a-zA-Z0-9_\-]+)\]?[:\s]+)"
        r"(?P<message>.*?)"
        r"(?:(?:\(|\[|,)?\s*latency[=:\s]+(?P<latency>\d+(?:\.\d+)?)\s*(?:ms)?\)?\]?)?$",
        re.IGNORECASE,
    ),
    # 2026-10-23 11:45:12,123 ERROR [payment-service] Connection lost
    re.compile(
        r"^(?P<timestamp>\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}[,\.]\d+)\s+"
        r"(?P<level>[A-Z]+)\s+"
        r"\[?(?P<service>[a-zA-Z0-9_\-]+)\]?[:\s]+"
        r"(?P<message>.*?)$"
    ),
    # Simple fallback: LEVEL: message
    re.compile(
        r"^(?:\[(?P<level>[A-Z]+)\]|(?P<level2>[A-Z]+))[:\s]+"
        r"(?:\[?(?P<service>[a-zA-Z0-9_\-]+)\]?[:\s]+)?"
        r"(?P<message>.*?)$"
    ),
]

def parse_log_line(line: str) -> Optional[Dict[str, Any]]:
    line = line.strip()
    if not line:
        return None

    # Check JSON log
    if line.startswith("{") and line.endswith("}"):
        try:
            data = json.loads(line)
            ts = data.get("timestamp") or datetime.now(timezone.utc).isoformat()
            lvl = str(data.get("level", "INFO")).upper()
            svc = str(data.get("service", "app"))
            msg = str(data.get("message", line))
            latency = float(data.get("latency_ms", data.get("latency", 0.0)))
            return {
                "timestamp": ts,
                "level": lvl,
                "service": svc,
                "message": msg,
                "latency_ms": latency,
                "raw_line": line,
            }
        except Exception:
            pass

    for pattern in LOG_REGEX_PATTERNS:
        m = pattern.match(line)
        if m:
            gd = m.groupdict()
            ts = gd.get("timestamp") or datetime.now(timezone.utc).isoformat()
            ts = ts.replace(",", ".")
            lvl = (gd.get("level") or gd.get("level2") or "INFO").upper()
            svc = gd.get("service") or "app"
            msg = gd.get("message") or ""
            latency_raw = gd.get("latency")
            latency_ms = float(latency_raw) if latency_raw else 0.0

            # Check if latency was embedded in message like "(latency=120ms)" or "took 250ms"
            if latency_ms == 0.0:
                lat_match = re.search(r"(?:latency[=:\s]+|took\s+|duration[=:\s]+)(\d+(?:\.\d+)?)\s*ms", msg, re.I)
                if lat_match:
                    latency_ms = float(lat_match.group(1))

            return {
                "timestamp": ts,
                "level": lvl,
                "service": svc,
                "message": msg.strip(),
                "latency_ms": latency_ms,
                "raw_line": line,
            }

    # Catch-all fallback
    now = datetime.now(timezone.utc).isoformat()
    return {
        "timestamp": now,
        "level": "INFO",
        "service": "app",
        "message": line,
        "latency_ms": 0.0,
        "raw_line": line,
    }

def ingest_logs_data(source_path_or_text: str, db_path: Optional[str] = None) -> Dict[str, Any]:
    lines: List[str] = []
    source_type = "text"
    is_path_candidate = "\n" not in source_path_or_text and len(source_path_or_text) < 256

    if is_path_candidate:
        try:
            path = Path(source_path_or_text)
            if path.exists() and path.is_file():
                source_type = f"file:{path.name}"
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    lines = f.readlines()
        except OSError:
            pass

    if not lines:
        lines = source_path_or_text.splitlines()

    parsed_records = []
    for line in lines:
        item = parse_log_line(line)
        if item:
            parsed_records.append(item)

    if not parsed_records:
        return {"status": "no_logs_parsed", "ingested_count": 0, "source": source_type}

    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.executemany(
            """
            INSERT INTO logs (timestamp, level, service, message, latency_ms, raw_line)
            VALUES (:timestamp, :level, :service, :message, :latency_ms, :raw_line)
            """,
            parsed_records,
        )
        conn.commit()
        return {
            "status": "success",
            "ingested_count": len(parsed_records),
            "source": source_type,
            "levels_breakdown": {
                lvl: sum(1 for r in parsed_records if r["level"] == lvl)
                for lvl in set(r["level"] for r in parsed_records)
            },
        }
    finally:
        conn.close()
