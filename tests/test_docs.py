import pytest
from pathlib import Path
from console.docs.store import DocStore
from console.docs.summarizer import summarize_text
from console.docs.tools import (
    create_doc,
    edit_section,
    version_history,
    summarize_doc,
    list_docs,
    set_doc_store,
)

@pytest.fixture
def doc_store(temp_dir):
    store = DocStore(temp_dir / "docs")
    set_doc_store(store)
    return store

def test_create_and_get_doc(doc_store):
    res = create_doc("Payment Gateway Architecture", "Core payment processing pipeline documentation.")
    assert res["status"] == "created"
    assert res["version"] == 1
    doc_id = res["doc_id"]
    assert "payment_gateway_architecture" in doc_id

    doc = doc_store.get_doc(doc_id)
    assert doc is not None
    assert doc["version"] == 1
    assert "Core payment processing" in doc["content"]

def test_edit_section_and_versioning(doc_store):
    create_res = create_doc(
        "Incident Runbook",
        "# Incident Runbook\n\n## Overview\nInitial triage steps.\n\n## Actions\nRestart server.",
        doc_id="incident_runbook",
    )
    assert create_res["version"] == 1

    edit_res = edit_section(
        doc_id="incident_runbook",
        section="Actions",
        new_content="1. Check telemetry.\n2. Scale deployment pods.\n3. Verify error rate.",
    )
    assert edit_res["status"] == "updated"
    assert edit_res["version"] == 2
    assert "diff" in edit_res

    history = version_history("incident_runbook")
    assert history["total_versions"] == 2
    assert history["current_version"] == 2
    assert len(history["history"]) == 2

def test_summarize_doc(doc_store):
    sample_text = """
    The distributed cache layer serves high throughput payment validation requests.
    Latency spikes occur when the Redis cluster undergoes failover replication.
    Fallback mechanisms bypass the cache to query PostgreSQL with exponential backoff.
    Alert thresholds trigger when error rates exceed two percent over five minutes.
    """
    create_doc("Cache Spec", sample_text, doc_id="cache_spec")
    summary = summarize_doc("cache_spec")
    assert "synopsis" in summary
    assert len(summary["key_points"]) > 0
    assert len(summary["keywords"]) > 0
    assert summary["version"] == 1

def test_list_docs(doc_store):
    create_doc("Service Alpha", "Alpha service handles user registration.")
    create_doc("Service Beta", "Beta service processes subscription billing.")
    docs = list_docs()
    assert len(docs) == 2
    titles = [d["title"] for d in docs]
    assert any("Alpha" in t for t in titles)
    assert any("Beta" in t for t in titles)
