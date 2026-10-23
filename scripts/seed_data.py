#!/usr/bin/env python3
"""Seed offline demo data for Console: documents, logs, memories, and tasks."""

from __future__ import annotations
import sys
from pathlib import Path

# Ensure root is in python path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from console.config import DATABASE_PATH, DOCS_DIR
from console.db import init_db
from console.docs.store import DocStore
from console.docs.tools import set_doc_store
from console.logs.analyzer import LogAnalyzer
from console.logs.ingest import ingest_logs_data
from console.logs.tools import set_log_analyzer
from console.memory.store import MemoryStore
from console.memory.tools import set_memory_store
from console.tasks.store import TaskStore
from console.tasks.tools import set_task_store

def seed():
    print("🌱 Seeding Console offline demo data...")

    # 1. Initialize Database
    init_db(DATABASE_PATH)
    print(f"  ✓ Database initialized at: {DATABASE_PATH}")

    # 2. Seed Documents
    doc_store = DocStore(DOCS_DIR)
    set_doc_store(doc_store)

    runbook_path = ROOT_DIR / "demo" / "sample_docs" / "runbook_payment_service.md"
    arch_path = ROOT_DIR / "demo" / "sample_docs" / "architecture_spec.md"

    if runbook_path.exists():
        doc_store.create_doc(
            title="Payment Service Operational Runbook",
            content=runbook_path.read_text(encoding="utf-8"),
            doc_id="runbook_payment_service",
        )
        print("  ✓ Seeded document: runbook_payment_service")

    if arch_path.exists():
        doc_store.create_doc(
            title="Console Control Plane Architecture",
            content=arch_path.read_text(encoding="utf-8"),
            doc_id="architecture_spec",
        )
        print("  ✓ Seeded document: architecture_spec")

    # 3. Seed Logs
    log_file = ROOT_DIR / "demo" / "sample_logs" / "payment_outage.log"
    if log_file.exists():
        res = ingest_logs_data(str(log_file), db_path=str(DATABASE_PATH))
        print(f"  ✓ Ingested {res['ingested_count']} log records from payment_outage.log")

    # 4. Seed Memory
    mem_store = MemoryStore(str(DATABASE_PATH))
    set_memory_store(mem_store)
    mem_store.remember("Primary payment gateway is Stripe in us-east-1 VPC", category="infrastructure")
    mem_store.remember("Fallback payment processor is Adyen Europe (activated on >5% circuit trip)", category="payments")
    mem_store.remember("Redis cluster failover requires pod rollout and cache flush command", category="runbook")
    mem_store.remember("Alexa+ voice command syntax requires explicit approval for doc section edits", category="policy")
    print("  ✓ Seeded 4 operational facts into memory store")

    # 5. Seed Tasks
    task_store = TaskStore(str(DATABASE_PATH))
    set_task_store(task_store)
    task_store.create_task("Diagnose Redis cluster connection timeouts in us-east-1", priority="critical")
    task_store.create_task("Verify Adyen Europe fallback processor webhook signatures", priority="high")
    task_store.create_task("Draft postmortem for October 23 payment latency spike", priority="medium")
    task_store.create_task("Review automated audit policies for Alexa+ operator voice actions", priority="low")
    print("  ✓ Seeded 4 engineering tasks into orchestration store")

    print("\n✨ Console environment successfully seeded with zero external accounts required!")

if __name__ == "__main__":
    seed()
