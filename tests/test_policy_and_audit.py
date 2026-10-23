import pytest
from console.policy.engine import PolicyViolationError

@pytest.mark.asyncio
async def test_policy_engine_validation(policy_engine):
    assert policy_engine.requires_approval("edit_section") is True
    assert policy_engine.requires_approval("create_doc") is False
    assert policy_engine.requires_approval("delete_task") is True

    # Policy violation for restricted doc names
    with pytest.raises(PolicyViolationError):
        policy_engine.validate_call("create_doc", {"title": "my .env backup", "content": "secret"})

    # Clean call passes
    policy_engine.validate_call("create_doc", {"title": "system architecture", "content": "clean"})

@pytest.mark.asyncio
async def test_audit_store_logging_and_trace(audit_store):
    exec_id = "exec_12345"
    audit_store.log(
        execution_id=exec_id,
        tool="create_doc",
        args={"title": "Runbook", "content": "Instructions"},
        result_summary="Doc created successfully",
        status="success",
        latency_ms=12.5,
    )

    trace = audit_store.get_trace(exec_id)
    assert len(trace) == 1
    assert trace[0]["tool"] == "create_doc"
    assert trace[0]["status"] == "success"
    assert trace[0]["args"]["title"] == "Runbook"

    recent = audit_store.get_recent_logs(10)
    assert len(recent) >= 1

@pytest.mark.asyncio
async def test_permission_gate_approval_flow(gate):
    # Safe tool runs immediately
    def safe_tool(val: int) -> int:
        return val * 2

    res_safe = await gate.execute_or_intercept("safe_tool", safe_tool, {"val": 21})
    assert res_safe == 42

    # Sensitive tool flagged for approval
    def edit_section(doc_id: str, section: str, new_content: str) -> str:
        return f"Updated {section} in {doc_id}"

    res_pending = await gate.execute_or_intercept(
        "edit_section",
        edit_section,
        {"doc_id": "doc_1", "section": "intro", "new_content": "New Intro"},
    )

    assert res_pending["status"] == "pending_approval"
    exec_id = res_pending["execution_id"]
    assert exec_id.startswith("exec_")

    # Trace shows pending state
    trace_info = gate.trace(exec_id)
    assert trace_info["chain_length"] == 1
    assert trace_info["pending_state"]["status"] == "pending"

    # Approve execution
    approved_res = await gate.approve(exec_id, approver="alexa_voice_agent")
    assert approved_res["status"] == "approved_and_executed"
    assert "Updated intro in doc_1" in approved_res["result"]

    # Trace shows both pending and approved events
    trace_updated = gate.trace(exec_id)
    assert trace_updated["chain_length"] == 2
    assert trace_updated["pending_state"]["status"] == "approved"
