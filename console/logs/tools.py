from __future__ import annotations
from typing import Any, Dict, List, Optional
from console.logs.ingest import ingest_logs_data
from console.logs.analyzer import LogAnalyzer

_default_analyzer: Optional[LogAnalyzer] = None

def get_log_analyzer() -> LogAnalyzer:
    global _default_analyzer
    if _default_analyzer is None:
        _default_analyzer = LogAnalyzer()
    return _default_analyzer

def set_log_analyzer(analyzer: LogAnalyzer) -> None:
    global _default_analyzer
    _default_analyzer = analyzer

def ingest_logs(source: str) -> Dict[str, Any]:
    """Ingest log records from a raw text payload or file path into the analytics store."""
    analyzer = get_log_analyzer()
    return ingest_logs_data(source, db_path=analyzer.db_path)

def detect_anomalies() -> Dict[str, Any]:
    """Detect operational anomalies: error spikes, repeated error bursts, and latency outliers using statistical heuristics."""
    analyzer = get_log_analyzer()
    return analyzer.detect_anomalies()

def error_cluster() -> List[Dict[str, Any]]:
    """Group similar error messages into clusters using token-overlap similarity analysis."""
    analyzer = get_log_analyzer()
    return analyzer.error_cluster()

def explain_incident(time_range: Optional[str] = None) -> Dict[str, Any]:
    """Synthesize detected anomalies and error clusters into a voice-friendly, human-readable incident explanation."""
    analyzer = get_log_analyzer()
    return analyzer.explain_incident(time_range=time_range)
