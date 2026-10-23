import pytest
from console.tasks.store import TaskStore
from console.tasks.tools import (
    create_task,
    list_tasks,
    chain,
    set_task_store,
)

@pytest.fixture
def task_setup(temp_db):
    store = TaskStore(str(temp_db))
    set_task_store(store)
    return store

def test_create_and_list_tasks(task_setup):
    t1 = create_task("Investigate payment gateway latency", priority="critical")
    assert t1["status"] == "pending"
    assert t1["priority"] == "critical"

    t2 = create_task("Update runbook documentation", priority="low")
    t3 = create_task("Scale redis read replica pods", priority="high")

    # Filter by priority
    crit_tasks = list_tasks(filter="critical")
    assert len(crit_tasks) == 1
    assert crit_tasks[0]["title"] == "Investigate payment gateway latency"

    # Filter by keyword
    redis_tasks = list_tasks(filter="redis")
    assert len(redis_tasks) == 1
    assert redis_tasks[0]["priority"] == "high"

    # All tasks
    all_tasks = list_tasks()
    assert len(all_tasks) == 3

def test_chain_workflow_parsing(task_setup):
    workflow_cmd = (
        "ingest logs from 'demo/sample_logs/payment_outage.log' "
        "then detect anomalies "
        "then explain incident "
        "then edit section doc_id 'postmortem' section 'Root Cause' 'Redis timeout' "
        "then create task 'Restart Redis node' high"
    )

    plan = chain(workflow_cmd)
    assert plan["dry_run"] is True
    assert plan["total_steps"] == 5

    steps = plan["execution_plan"]
    assert steps[0]["tool"] == "ingest_logs"
    assert steps[1]["tool"] == "detect_anomalies"
    assert steps[2]["tool"] == "explain_incident"
    assert steps[3]["tool"] == "edit_section"
    assert steps[3]["requires_approval"] is True
    assert steps[4]["tool"] == "create_task"
    assert steps[4]["requires_approval"] is False
    assert steps[4]["inferred_args"]["priority"] == "high"

    assert "voice_summary" in plan
    assert "Step 4: Execute edit section (note: this will require your approval)" in plan["voice_summary"]
