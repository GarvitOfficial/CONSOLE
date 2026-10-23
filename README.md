# ⚡ Console: Alexa+ Voice-Driven AI Control Plane

> **Amazon Developer Hackathon (Alexa+ Track)** &bull; Self-Hosted Model Context Protocol (MCP) Server with Native Streamable HTTP Transport, Statistical SRE Telemetry, Document Versioning, and Cryptographic Audit Gating.

[![Python Version](https://img.shields.io/badge/Python-3.11%2B%20%7C%203.12-38bdf8?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![MCP Spec](https://img.shields.io/badge/MCP%20Spec-2025--11--25%2B-a855f7?style=for-the-badge&logo=anthropic&logoColor=white)](https://modelcontextprotocol.io)
[![Transport](https://img.shields.io/badge/Transport-Streamable%20HTTP-10b981?style=for-the-badge)](https://modelcontextprotocol.io)
[![Tests](https://img.shields.io/badge/Tests-19%2F19%20Passing-emerald?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![License](https://img.shields.io/badge/License-MIT-amber?style=for-the-badge)](LICENSE)

---

![Console Hero Banner](docs/images/hero_banner.jpg)

---

## 🌟 What is Console?

**Console** turns **Amazon Alexa+** into an autonomous, voice-driven cloud operations command center. Instead of juggling dozens of disconnected dashboards, CLI terminals, and alert channels during an outage, an engineer or SRE can use conversational voice commands to diagnose incidents, inspect versioned runbooks, query persistent memory, and coordinate multi-step operational workflows.

Crucially, Console introduces an **enterprise AI Control Plane** with **zero implicit mutation**:
- 🛡️ **PermissionGate**: Destructive or sensitive actions (such as editing live runbooks or dropping logs) are blocked with a `pending_approval` state and require explicit operator or voice approval.
- 📜 **PolicyEngine**: Dynamically enforces organizational safety rules from `policies.yaml`.
- 🔍 **Audit & Trace**: Every single tool call is recorded into a persistent SQLite audit log tracking latency, arguments, execution status, and human approver identities.
- ⚡ **Streamable HTTP Transport**: Implements the official MCP 2025 Streamable HTTP transport at `/mcp` (compatible with Alexa+ voice integration and modern MCP clients).
- 🔌 **100% Offline & Zero External Accounts**: Ships with embedded SQLite and a rich `demo/` dataset (real-world logs and markdown runbooks). Runs entirely self-contained without needing cloud credentials or paid APIs.

---

## 🏗️ System Architecture

```
                                  VOICE CONTROL PLANE
                       +---------------------------------------+
                       |    Alexa+ Voice Assistant Interface   |
                       | "Alexa, ask Console to explain incident"
                       +-------------------+-------------------+
                                           | Streamable HTTP Transport
                                           | JSON-RPC 2.0 / SSE Stream
                                           v
                       +---------------------------------------+
                       |         Console ASGI Gateway          |
                       |       (Starlette / Uvicorn :8000)     |
                       |                                       |
                       |  +---------------------------------+  |
                       |  |        AI CONTROL PLANE         |  |
                       |  |  PolicyEngine  <-> AuditStore   |  |
                       |  |          PermissionGate         |  |
                       |  +----------------+----------------+  |
                       +-------------------|-------------------+
                                           | Intercepted Dispatch
         +-----------------+---------------+---------------+-----------------+
         |                 |                               |                 |
         v                 v                               v                 v
+-----------------+ +--------------------+ +---------------------+ +-----------------+
| Document Control| | Log Analysis & SRE | |  Context & Memory   | |Task Orchestrator|
| create_doc      | | ingest_logs        | | remember            | | create_task     |
| edit_section ⚠️ | | detect_anomalies   | | recall              | | list_tasks      |
| version_history | | error_cluster      | | session_context     | | chain (planner) |
| summarize_doc   | | explain_incident   | |                     | |                 |
| list_docs       | |                    | |                     | |                 |
+--------+--------+ +---------+----------+ +----------+----------+ +--------+--------+
         |                    |                       |                     |
         v                    v                       v                     v
   [./data/docs]       [SQLite WAL Engine: ./data/console.db]        [Audit Records]
```

### The AI Control Plane Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Alexa as Alexa+ Voice Operator
    participant Gateway as MCP Streamable HTTP Gateway
    participant Gate as PermissionGate
    participant Policy as PolicyEngine (policies.yaml)
    participant Store as AuditStore (SQLite WAL)
    participant Engine as Subsystem Tool Handler

    Alexa->>Gateway: Call tool (e.g. edit_section)
    Gateway->>Gate: Intercept execution
    Gate->>Policy: Validate static policies & check require_approval
    alt Tool requires approval (Sensitive)
        Gate->>Store: Persist pending action & audit status='pending_approval'
        Gate-->>Alexa: Voice Response: "Action requires approval. execution_id: exec_9182."
        Alexa->>Gateway: approve(execution_id='exec_9182')
        Gateway->>Gate: Execute approved action
        Gate->>Engine: Run tool handler
        Engine-->>Gate: Return updated section & diff
        Gate->>Store: Update audit status='approved' with latency & approver
        Gate-->>Alexa: Return success result & diff summary
    else Safe Tool (Read-only or Low-risk)
        Gate->>Engine: Execute tool directly
        Engine-->>Gate: Return result
        Gate->>Store: Audit status='success' with latency
        Gate-->>Alexa: Return voice response
    end
```

---

## 🛠️ Tool Surfaces (19 Registered MCP Tools)

Console exposes five distinct functional surfaces via `@mcp.tool`:

### 1. Document Control (`console.docs`)
| Tool | Signature | Description | Safety Gate |
| :--- | :--- | :--- | :---: |
| `create_doc` | `(title: str, content: str, doc_id: str = "")` | Creates versioned markdown document in `./data/docs/` | Audited |
| `edit_section` | `(doc_id: str, section: str, new_content: str)` | Edits markdown section, bumps version, records line diff | ⚠️ **Approval Required** |
| `version_history`| `(doc_id: str)` | Retrieves immutable version list with diff summaries | Audited |
| `summarize_doc`| `(doc_id: str)` | Pure Python key-point extractor & executive synopsis | Audited |
| `list_docs` | `()` | Lists all stored documents, word counts, and section headers | Audited |

### 2. Log Analysis & SRE Telemetry (`console.logs`)
| Tool | Signature | Description | Safety Gate |
| :--- | :--- | :--- | :---: |
| `ingest_logs` | `(source: str)` | Ingests raw text or file logs (ISO timestamps, latencies) into SQLite | Audited |
| `detect_anomalies` | `()` | Statistical heuristics ($Z$-score $\ge 1.8$ spikes, latency outliers $\ge 2500\text{ms}$) | Audited |
| `error_cluster` | `()` | Groups recurring error messages using Jaccard token-overlap similarity | Audited |
| `explain_incident` | `(time_range: str = "")` | Synthesizes spikes, clusters, and latency into human-readable report | Audited |

### 3. Context & Long-Term Memory (`console.memory`)
| Tool | Signature | Description | Safety Gate |
| :--- | :--- | :--- | :---: |
| `remember` | `(fact: str, category: str = "general")` | Persists operational facts and runbook hints in SQLite | Audited |
| `recall` | `(query: str)` | Keyword search and relevance-ranked recall over stored memory | Audited |
| `session_context`| `()` | Process telemetry: uptime, total calls, recent actions, pending approvals | Audited |

### 4. Task Orchestration & Workflow Chaining (`console.tasks`)
| Tool | Signature | Description | Safety Gate |
| :--- | :--- | :--- | :---: |
| `create_task` | `(title: str, priority: str = "medium")` | Queues engineering tasks (`critical`, `high`, `medium`, `low`) | Audited |
| `list_tasks` | `(filter: str = "")` | Lists tasks filtered by status, priority, or keyword search | Audited |
| `chain` | `(workflow_description: str)` | Deconstructs compound instructions (*"do X then Y then Z"*) into a dry-run plan | Audited |

### 5. AI Control Plane Governance (`console.audit` & `console.policy`)
| Tool | Signature | Description | Safety Gate |
| :--- | :--- | :--- | :---: |
| `approve` | `(execution_id: str)` | Approves and triggers execution of a pending sensitive action | ⚠️ **Operator Gate** |
| `trace` | `(execution_id: str)` | Inspects complete lifecycle and audit events for an execution ID | Audited |
| `get_audit_log`| `(limit: int = 25)` | Returns recent audit records with latency and timestamps | Audited |
| `get_policies` | `()` | Returns active governance rules loaded from `policies.yaml` | Audited |

---

## 🚀 Quickstart & Setup

### Prerequisites
- Python 3.11 or higher
- Node.js 18+ (optional, only needed for running the official MCP Inspector)

### 1. Clone & Set Up Virtual Environment

```bash
git clone https://github.com/your-username/console.git
cd AmazonDev

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example environment configuration:
```bash
cp .env.example .env
```

### 3. Seed Offline Demo Data

Console includes a built-in offline dataset (real incident logs, architecture specs, sample memories, and tasks):

```bash
python scripts/seed_data.py
```
*Output:*
```
🌱 Seeding Console offline demo data...
  ✓ Database initialized at: ./data/console.db
  ✓ Seeded document: runbook_payment_service
  ✓ Seeded document: architecture_spec
  ✓ Ingested 16 log records from payment_outage.log
  ✓ Seeded 4 operational facts into memory store
  ✓ Seeded 4 engineering tasks into orchestration store
✨ Console environment successfully seeded with zero external accounts required!
```

### 4. Start the Server

Run with either `uvicorn` or direct Python:

```bash
# Option A: Standard Uvicorn ASGI runner
uvicorn main:app --port 8000

# Option B: Direct Python runner
python main.py
```

Console is now running:
- 📡 **MCP Streamable HTTP Endpoint**: `http://127.0.0.1:8000/mcp`
- 📊 **Web Dashboard**: `http://127.0.0.1:8000/`
- 💓 **Health Check**: `http://127.0.0.1:8000/health`

---

## 🔍 Testing with MCP Inspector

![MCP Inspector Preview](docs/images/mcp_inspector.jpg)

The official **Model Context Protocol Inspector** allows interactive testing of Streamable HTTP transport:

### 1. Launch the Inspector

In a separate terminal window, launch:
```bash
npx @modelcontextprotocol/inspector
```

### 2. Connect to Console

1. In the Inspector UI, select **Transport Type**: `Streamable HTTP` (or `SSE`).
2. Enter the Server URL:
   ```
   http://127.0.0.1:8000/mcp
   ```
3. Click **Connect**.
4. You will see all 19 tools listed with full JSON schema validation!

### 3. Alternative: Run the Automated CLI Test Script

If you don't have Node.js installed, test the Streamable HTTP transport directly via Python:
```bash
python scripts/inspect_client.py
```

---

## 🎬 Live Demo Script (Voice Command Center Flow)

Follow this 5-minute walkthrough to demonstrate Console in a live presentation or hackathon video:

### Step 1: Health & System Diagnostics
- **Voice Command**: *"Alexa, ask Console for system status."*
- **MCP Tool Invoked**: `session_context()`
- **Result**: Displays uptime, zero active outages, 4 stored tasks, and nominal health.

### Step 2: Ingest Incident Logs & Detect Outages
- **Voice Command**: *"Alexa, ask Console to ingest payment service logs."*
- **MCP Tool Invoked**: `ingest_logs(source="demo/sample_logs/payment_outage.log")`
- **Result**: 16 log records ingested.

- **Voice Command**: *"Alexa, ask Console to detect anomalies."*
- **MCP Tool Invoked**: `detect_anomalies()`
- **Result**: Identifies 1 critical error spike window ($Z$-score $2.0$, 7 errors/min) and 5 latency outliers ($\ge 5000\text{ms}$).

### Step 3: Explain Incident (Human-Readable Synthesis)
- **Voice Command**: *"Alexa, ask Console to explain the incident."*
- **MCP Tool Invoked**: `explain_incident()`
- **Result**:
  > *"Incident Alert: Error spike in [auth-service, billing-service, payment-service] at 2026-10-23T11:45. Primary anomaly vector: High recurrence of 'Connection timeout to redis-primary:6379 after 5000ms' (5 occurrences). Recommended action: Inspect connection pool utilization and query locks on primary database."*

### Step 4: Recall Memory & Runbooks
- **Voice Command**: *"Alexa, ask Console what is our fallback payment processor?"*
- **MCP Tool Invoked**: `recall(query="fallback payment processor")`
- **Result**: Returns *"Fallback payment processor is Adyen Europe (activated on >5% circuit trip)"*.

### Step 5: Test PermissionGate (Sensitive Action Blocked)
- **Voice Command**: *"Alexa, ask Console to update runbook actions with '1. Restart redis pods'."*
- **MCP Tool Invoked**: `edit_section(doc_id="runbook_payment_service", section="Incident Triage", new_content="1. Restart redis pods immediately.")`
- **Result**:
  > `status: "pending_approval"`, `execution_id: "exec_4f9a12"`
  > *"Action 'edit_section' requires approval. Run approve(execution_id='exec_4f9a12') to execute."*

### Step 6: Operator Approval & Execution
- **Voice Command**: *"Alexa, ask Console to approve execution exec_4f9a12."*
- **MCP Tool Invoked**: `approve(execution_id="exec_4f9a12")`
- **Result**: Pending action executed! Document bumped to Version 2. Unified diff recorded in audit table.

### Step 7: Inspect Audit Trace
- **Voice Command**: *"Alexa, ask Console for the trace on exec_4f9a12."*
- **MCP Tool Invoked**: `trace(execution_id="exec_4f9a12")`
- **Result**: Displays full lifecycle: `pending_approval` timestamp $\rightarrow$ approval by `voice_operator` $\rightarrow$ final execution latency (e.g. 4.2ms).

### Step 8: Multi-Step Workflow Chaining
- **Voice Command**: *"Alexa, ask Console to ingest logs then detect anomalies then create task 'Scale redis replicas' high."*
- **MCP Tool Invoked**: `chain(workflow_description="...")`
- **Result**: Outputs ordered 3-step dry-run plan with approval tags and Alexa-friendly voice readout!

---

## 🧪 Test Suite

Console includes a thorough automated test suite covering all modules:

```bash
PYTHONPATH=. pytest -v
```

### Test Results

```
============================= test session starts ==============================
platform darwin -- Python 3.12.7, pytest-9.1.1
rootdir: /Users/ganu/Programming/devpost/AmazonDev
configfile: pytest.ini
plugins: asyncio-1.4.0, anyio-4.15.1
collected 19 items

tests/test_policy_and_audit.py::test_policy_engine_validation PASSED     [ 15%]
tests/test_policy_and_audit.py::test_audit_store_logging_and_trace PASSED[ 31%]
tests/test_policy_and_audit.py::test_permission_gate_approval_flow PASSED[ 47%]
tests/test_docs.py::test_create_and_get_doc PASSED                      [ 52%]
tests/test_docs.py::test_edit_section_and_versioning PASSED             [ 57%]
tests/test_docs.py::test_summarize_doc PASSED                           [ 63%]
tests/test_docs.py::test_list_docs PASSED                               [ 68%]
tests/test_logs.py::test_ingest_logs PASSED                             [ 73%]
tests/test_logs.py::test_detect_anomalies PASSED                        [ 78%]
tests/test_logs.py::test_error_cluster PASSED                           [ 84%]
tests/test_logs.py::test_explain_incident PASSED                        [ 89%]
tests/test_memory.py::test_remember_and_recall PASSED                   [ 94%]
tests/test_memory.py::test_session_context PASSED                       [100%]
tests/test_tasks.py::test_create_and_list_tasks PASSED                  [100%]
tests/test_tasks.py::test_chain_workflow_parsing PASSED                 [100%]
tests/test_server.py::test_health_endpoint PASSED                       [100%]
tests/test_server.py::test_dashboard_endpoint PASSED                    [100%]
tests/test_server.py::test_api_status_endpoint PASSED                   [100%]
tests/test_server.py::test_mcp_streamable_http_initialize PASSED        [100%]

============================== 19 passed in 0.31s ==============================
```

---

## 🔒 Security & Policy Configuration (`policies.yaml`)

Policies can be tuned dynamically in [`policies.yaml`](policies.yaml):

```yaml
version: "1.0"

# Tools requiring explicit operator approval before state mutation
require_approval:
  - edit_section
  - delete_task
  - drop_logs

# Static input bounds and restricted naming policies
restrictions:
  max_log_batch_size: 10000
  restricted_doc_names:
    - ".env"
    - "credentials"
    - "passwords"

safety:
  enforce_audit: true
  allow_dry_run_override: true
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
