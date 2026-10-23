import pytest
from console.memory.store import MemoryStore
from console.memory.session import SessionTracker
from console.audit.audit_store import AuditStore
from console.memory.tools import (
    remember,
    recall,
    session_context,
    set_memory_store,
    set_session_tracker,
)

@pytest.fixture
def memory_setup(temp_db):
    store = MemoryStore(str(temp_db))
    tracker = SessionTracker(str(temp_db))
    set_memory_store(store)
    set_session_tracker(tracker)
    return store, tracker

def test_remember_and_recall(memory_setup):
    store, tracker = memory_setup
    r1 = remember("Primary payment gateway is Stripe in us-east-1", category="infrastructure")
    assert r1["status"] == "stored"
    assert r1["id"] is not None

    r2 = remember("Fallback payment processor is Adyen for EU customers", category="payments")
    r3 = remember("Redis cluster failover requires pod restart", category="runbook")

    results = recall("Stripe payment")
    assert len(results) >= 1
    assert "Stripe" in results[0]["fact"]
    assert results[0]["relevance_score"] > 0

    results_adyen = recall("Adyen EU")
    assert len(results_adyen) >= 1
    assert "Adyen" in results_adyen[0]["fact"]

def test_session_context(memory_setup, temp_db):
    store, tracker = memory_setup
    audit = AuditStore(str(temp_db))

    # Add audit log
    audit.log(
        execution_id="exec_test_session",
        tool="remember",
        args={"fact": "Test"},
        result_summary="Stored",
        status="success",
        latency_ms=5.0,
    )

    tracker.record_call("remember")
    tracker.record_call("recall")

    ctx = session_context()
    assert ctx["total_tool_calls"] >= 1
    assert len(ctx["last_actions"]) >= 1
    assert ctx["last_actions"][0]["execution_id"] == "exec_test_session"
    assert "session_uptime_seconds" in ctx
    assert ctx["system_health"] in ("nominal", "degraded")
