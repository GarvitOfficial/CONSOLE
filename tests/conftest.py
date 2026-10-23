import pytest
import tempfile
import os
from pathlib import Path
from console.db import init_db
from console.policy.engine import PolicyEngine
from console.audit.audit_store import AuditStore
from console.audit.gate import PermissionGate

@pytest.fixture
def temp_dir():
    with tempfile.TemporaryDirectory() as tmp:
        yield Path(tmp)

@pytest.fixture
def temp_db(temp_dir):
    db_path = temp_dir / "test_console.db"
    init_db(db_path)
    return db_path

@pytest.fixture
def audit_store(temp_db):
    return AuditStore(str(temp_db))

@pytest.fixture
def policy_engine(temp_dir):
    policy_file = temp_dir / "test_policies.yaml"
    policy_file.write_text(
        """
version: "1.0"
require_approval:
  - edit_section
  - delete_task
restrictions:
  max_log_batch_size: 100
  restricted_doc_names:
    - ".env"
    - "credentials"
"""
    )
    return PolicyEngine(policy_file)

@pytest.fixture
def gate(policy_engine, audit_store):
    return PermissionGate(policy_engine, audit_store)
