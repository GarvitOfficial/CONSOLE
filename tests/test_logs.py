import pytest
from console.logs.analyzer import LogAnalyzer
from console.logs.tools import (
    ingest_logs,
    detect_anomalies,
    error_cluster,
    explain_incident,
    set_log_analyzer,
)

SAMPLE_LOGS = """
2026-10-23T11:40:01Z [INFO] api-gateway: Health check OK (latency=15ms)
2026-10-23T11:40:02Z [INFO] payment-service: Processed transaction 1001 (latency=45ms)
2026-10-23T11:45:10Z [ERROR] payment-service: Connection timeout to redis-primary:6379 after 5000ms (latency=5020ms)
2026-10-23T11:45:11Z [ERROR] payment-service: Connection timeout to redis-primary:6379 after 5000ms (latency=5015ms)
2026-10-23T11:45:12Z [ERROR] payment-service: Connection timeout to redis-primary:6379 after 5000ms (latency=5030ms)
2026-10-23T11:45:13Z [ERROR] payment-service: Connection timeout to redis-primary:6379 after 5000ms (latency=5025ms)
2026-10-23T11:45:14Z [CRITICAL] payment-service: Circuit breaker OPEN for redis cluster
2026-10-23T11:45:15Z [ERROR] auth-service: Failed to validate token for user 9482 (latency=3200ms)
2026-10-23T11:45:16Z [ERROR] auth-service: Failed to validate token for user 1192 (latency=3100ms)
2026-10-23T11:46:00Z [INFO] api-gateway: Health check degraded (latency=80ms)
"""

@pytest.fixture
def log_analyzer(temp_db):
    analyzer = LogAnalyzer(str(temp_db))
    set_log_analyzer(analyzer)
    return analyzer

def test_ingest_logs(log_analyzer):
    res = ingest_logs(SAMPLE_LOGS)
    assert res["status"] == "success"
    assert res["ingested_count"] == 10
    assert res["levels_breakdown"]["ERROR"] == 6
    assert res["levels_breakdown"]["CRITICAL"] == 1

def test_detect_anomalies(log_analyzer):
    ingest_logs(SAMPLE_LOGS)
    anomalies = detect_anomalies()
    assert anomalies["anomalies_detected"] is True
    assert anomalies["total_logs_analyzed"] == 10

    # Error spikes
    assert anomalies["error_spikes_count"] >= 1
    spike = anomalies["error_spikes"][0]
    assert spike["error_count"] >= 4

    # Repeated errors
    assert anomalies["repeated_errors_count"] >= 1
    assert any("redis-primary" in r["sample"] for r in anomalies["repeated_errors"])

    # Latency outliers
    assert anomalies["latency_outliers_count"] >= 1
    assert any(o["latency_ms"] >= 5000 for o in anomalies["latency_outliers"])

def test_error_cluster(log_analyzer):
    ingest_logs(SAMPLE_LOGS)
    clusters = error_cluster()
    assert len(clusters) >= 2
    # Check top cluster is the redis connection timeout
    top = clusters[0]
    assert top["count"] == 4
    assert "payment-service" in top["affected_services"]

def test_explain_incident(log_analyzer):
    ingest_logs(SAMPLE_LOGS)
    incident = explain_incident()
    assert "Incident Alert" in incident["headline"] or "Degraded" in incident["headline"]
    assert "payment-service" in incident["impacted_services"]
    assert len(incident["recommended_actions"]) > 0
    assert len(incident["top_error_clusters"]) >= 1
    assert "redis" in incident["root_cause_hypothesis"].lower() or "timeout" in incident["root_cause_hypothesis"].lower()
