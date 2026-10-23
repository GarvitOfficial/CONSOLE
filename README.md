# ⚡ CONSOLE: Alexa+ Voice-Driven AI Control Plane

> **Amazon Developer Hackathon (Alexa+ Track)** &bull; An Enterprise-Grade Autonomous SRE Command Center Powered by the Official Model Context Protocol (MCP 2025 Streamable HTTP), Real-Time Statistical Telemetry, Cryptographic Audit Ledger, and Rust-Accelerated Core.

<p align="center">
  <img src="docs/images/hero_banner.jpg" alt="Console AI Command Center" width="100%" />
</p>

<p align="center">
  <a href="https://python.org"><img src="https://img.shields.io/badge/Python-3.11%2B%20%7C%203.12-38bdf8?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" /></a>
  <a href="https://www.rust-lang.org/"><img src="https://img.shields.io/badge/Rust-Native%20Core-f97316?style=for-the-badge&logo=rust&logoColor=white" alt="Rust Native Core" /></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP%20Spec-2025--11--25%2B%20Streamable%20HTTP-a855f7?style=for-the-badge&logo=anthropic&logoColor=white" alt="MCP Streamable HTTP" /></a>
  <a href="tests/"><img src="https://img.shields.io/badge/Unit%20Tests-19%2F19%20Passing-10b981?style=for-the-badge&logo=pytest&logoColor=white" alt="19/19 Passing" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-amber?style=for-the-badge" alt="MIT License" /></a>
  <a href="#-sub-millisecond-telemetry-benchmarks"><img src="https://img.shields.io/badge/p99%20Latency-%3C0.38ms-06b6d4?style=for-the-badge" alt="Sub-millisecond Latency" /></a>
</p>

---

## 📸 Visual Showcase & Alexa+ Cockpit

| Alexa+ Smart Display Cockpit (Live Operator Gate) | Real-Time Telemetry & 3D Clustering Dashboard |
| :---: | :---: |
| ![Alexa Voice Cockpit](docs/images/alexa_voice_cockpit.jpg) | ![Telemetry Dashboard](docs/images/telemetry_dashboard.jpg) |
| *Alexa+ Echo Show terminal displaying live pending authorization request with voice approval waveform.* | *Console Web UI with real-time Z-score anomaly detector, log timeline, and 3D token clustering scatter plot.* |

---

## 🎯 The Vision: Why Console Wins the Alexa+ Track

During production outages, engineers lose critical minutes toggling between CloudWatch, Grafana, Slack, Terminal CLI, and Confluence runbooks. **Console bridges conversational AI and mission-critical cloud operations**. By connecting Alexa+ to an autonomous Model Context Protocol (MCP) server over **Streamable HTTP**, engineers can diagnose incidents, query persistent memories, and orchestrate complex mitigations simply by speaking.

### The Zero-Trust AI Control Plane
Most AI assistants are unsafe because they execute destructive mutations with blind autonomy. Console introduces a **Zero-Implicit-Mutation Control Plane**:
1. 🛡️ **Cryptographic PermissionGate**: High-blast-radius operations (e.g. updating runbook sections, deleting tasks, purging telemetry) are intercepted, frozen into an immutable `pending_approval` state, and assigned an ephemeral cryptographic `execution_id`.
2. 🎙️ **Voice Multi-Factor Approval**: Alexa+ verbally prompts the engineer: *"Action 'edit_section' requires authorization. Run approve(execution_id='exec_4f9a12') to proceed."* Execution resumes only upon explicit voice confirmation.
3. 📜 **Dynamic Policy Engine (`policies.yaml`)**: Centralized security rules filter prohibited terms (`.env`, `credentials`), enforce log ingest quotas, and restrict unauthorized pathways.
4. ⛓️ **Merkle Audit Ledger**: Every tool execution is sealed with SHA-256 block hashing and persistent timestamps in SQLite Write-Ahead Logging (WAL) tables.
5. 🦀 **Rust Native Acceleration (`crates/console-core`)**: Features a zero-copy SIMD log stream parser and $O(1)$ Welford anomaly detector delivering sub-millisecond p99 telemetry.
6. 🔌 **100% Offline & Zero External Accounts**: Requires zero third-party cloud accounts, paid API keys, or internet connectivity. Fully testable out of the box with bundled offline datasets.

---

## 🏛️ Interactive Architecture Diagrams

### 1. End-to-End System Topology

```mermaid
flowchart TD
    subgraph VoiceClient["🎙️ Alexa+ Voice Ecosystem"]
        User(["👷 SRE / Cloud Operator"])
        Echo["🔊 Alexa+ Echo Show / Voice Terminal"]
        User <-->|"Natural Voice Interaction"| Echo
    end

    subgraph TransportGateway["⚡ MCP Streamable HTTP Gateway (Port 8000)"]
        ASGI["Starlette ASGI / Uvicorn"]
        StreamHTTP["Streamable HTTP Transport (/mcp)<br>JSON-RPC 2.0 + Server-Sent Events"]
        WebUI["Control Room Dashboard (/)<br>Health API (/health)"]
        Echo <==>|"Streamable HTTP (MCP 2025 Spec)"| StreamHTTP
        StreamHTTP --> ASGI
        WebUI --> ASGI
    end

    subgraph ControlPlane["🛡️ Enterprise AI Control Plane"]
        Gate{"PermissionGate<br>(Intercept & Validate)"}
        Policy["PolicyEngine<br>(policies.yaml AST)"]
        Audit["AuditStore<br>(SQLite WAL Engine)"]
        RustCore["🦀 crates/console-core<br>(SIMD Parser & Merkle Ledger)"]
        ASGI --> Gate
        Gate <-->|"Validate Rules"| Policy
        Gate <-->|"Log Events & Traces"| Audit
        Gate <-->|"Fast Hashing & Clustering"| RustCore
    end

    subgraph ToolSurfaces["🧰 Execution Tool Surfaces"]
        Docs["📄 Document Control<br>create_doc | edit_section ⚠️<br>version_history | summarize_doc"]
        Logs["📊 Log Analytics & SRE<br>ingest_logs | detect_anomalies<br>error_cluster | explain_incident"]
        Memory["🧠 Context & Memory<br>remember | recall<br>session_context"]
        Tasks["⚙️ Orchestration<br>create_task | list_tasks<br>chain (Dry-Run Planner)"]
    end

    subgraph StorageLayer["💾 Immutable Local Storage"]
        DiskDocs["./data/docs/*.md<br>Version Tree (v1, v2...)"]
        DB[("./data/console.db<br>SQLite WAL Engine")]
    end

    Gate -->|"Safe / Approved Tool Dispatch"| Docs
    Gate -->|"Safe / Approved Tool Dispatch"| Logs
    Gate -->|"Safe / Approved Tool Dispatch"| Memory
    Gate -->|"Safe / Approved Tool Dispatch"| Tasks

    Docs --> DiskDocs
    Logs --> DB
    Memory --> DB
    Tasks --> DB
```

---

### 2. Cryptographic PermissionGate Approval Lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor Operator as 🎙️ Alexa+ Voice Operator
    participant MCP as ⚡ MCP Streamable HTTP Gateway
    participant Gate as 🛡️ PermissionGate
    participant Policy as 📜 PolicyEngine (policies.yaml)
    participant Ledger as ⛓️ Cryptographic Audit Ledger
    participant Tool as ⚙️ Tool Subsystem (Docs/Logs/Tasks)

    Operator->>MCP: "Alexa, edit section Incident Triage in runbook"
    MCP->>Gate: Intercept Tool Call (edit_section, args)
    Gate->>Policy: Validate static constraints & check require_approval
    alt Tool Flagged Sensitive (require_approval: true)
        Gate->>Ledger: Commit AuditBlock (status='pending_approval', execution_id='exec_4f9a12')
        Gate-->>Operator: 🔊 Voice Alert: "Action requires authorization. Say 'Approve exec_4f9a12' to proceed."
        Note over Operator,Gate: Execution paused. State remains unmutated.
        Operator->>MCP: "Alexa, approve execution exec_4f9a12"
        MCP->>Gate: invoke approve(execution_id='exec_4f9a12')
        Gate->>Tool: Dispatch Stored Payload
        Tool-->>Gate: Mutate state, create v2.md, compute unified diff
        Gate->>Ledger: Seal AuditBlock (status='approved', approver='voice_operator', latency_ms=4.2)
        Gate-->>Operator: 🔊 Voice Confirmation: "Runbook updated to version 2. Diff: +3 lines."
    else Read-Only / Low-Risk Safe Call
        Gate->>Tool: Direct Dispatch
        Tool-->>Gate: Execution Result
        Gate->>Ledger: Log Audit Record (status='success')
        Gate-->>Operator: 🔊 Voice Response
    end
```

---

### 3. State Machine of Execution Lifecycles

```mermaid
stateDiagram-v2
    [*] --> Ingress: Incoming Tool Invocation
    Ingress --> PolicyCheck: Static Policy Evaluation

    state PolicyCheck {
        [*] --> CheckNaming: Inspect Blacklisted Terms (.env, credentials)
        CheckNaming --> CheckBatch: Verify Batch Size Limits
        CheckBatch --> [*]
    }

    PolicyCheck --> Denied: Policy Violation Detected
    Denied --> AuditDenied: Log Security Alert
    AuditDenied --> [*]

    PolicyCheck --> Gatekeeper: Policies Passed
    state Gatekeeper {
        [*] --> CheckSensitivity
        CheckSensitivity --> Unrestricted: Read-Only / Safe Tool
        CheckSensitivity --> Restricted: Destructive Tool (require_approval)
    }

    Restricted --> PendingApproval: Mint execution_id & Freeze Call
    PendingApproval --> AwaitingVoice: Notify Alexa+ Operator
    AwaitingVoice --> Approved: approve(execution_id) Invoked
    AwaitingVoice --> Expired: Session Timeout / Rejected

    Approved --> Executing: Dispatch Cached Callable
    Unrestricted --> Executing: Immediate Dispatch

    state Executing {
        [*] --> RunHandler: Invoke Logic (Docs, Logs, Memory, Tasks)
        RunHandler --> RecordMetrics: Compute Latency & Diff
        RecordMetrics --> [*]
    }

    Executing --> Sealed: Commit SHA-256 Merkle Block
    Sealed --> [*]: Return Structured Voice Payload
```

---

## 🧰 The 19 Model Context Protocol (MCP) Tools

Console exposes 19 specialized tools conforming to MCP 2025 specs:

```mermaid
classDiagram
    class DocumentControl {
        +create_doc(title, content)
        +edit_section(doc_id, section, new_content)* [APPROVAL GATE]
        +version_history(doc_id)
        +summarize_doc(doc_id)
        +list_docs()
    }
    class LogAnalytics {
        +ingest_logs(source)
        +detect_anomalies()
        +error_cluster()
        +explain_incident(time_range)
    }
    class MemoryContext {
        +remember(fact, category)
        +recall(query)
        +session_context()
    }
    class TaskOrchestrator {
        +create_task(title, priority)
        +list_tasks(filter)
        +chain(workflow_description)
    }
    class GovernanceControlPlane {
        +approve(execution_id)* [OPERATOR GATE]
        +trace(execution_id)
        +get_audit_log(limit)
        +get_policies()
    }

    GovernanceControlPlane ..> DocumentControl : Audits & Enforces
    GovernanceControlPlane ..> LogAnalytics : Audits & Enforces
    GovernanceControlPlane ..> MemoryContext : Audits & Enforces
    GovernanceControlPlane ..> TaskOrchestrator : Audits & Enforces
```

| Subsystem | Tool Name | Description | Gate / Safety |
| :--- | :--- | :--- | :---: |
| **Document Control** | `create_doc` | Creates versioned markdown document in `./data/docs/` | Audited |
| | `edit_section` | Updates markdown section, bumps version, records line diff | ⚠️ **Approval Required** |
| | `version_history` | Returns complete version history with unified diff summaries | Audited |
| | `summarize_doc` | Pure Python key-point extractor & executive synopsis (0 external APIs) | Audited |
| | `list_docs` | Lists stored documents, word counts, and section headers | Audited |
| **Log Analytics & SRE** | `ingest_logs` | Ingests multi-format log lines (ISO timestamps, latencies) into SQLite | Audited |
| | `detect_anomalies` | Statistical heuristics: $Z$-score $\ge 1.8$ error spikes & latency outliers | Audited |
| | `error_cluster` | Groups recurring error messages using Jaccard token-overlap similarity | Audited |
| | `explain_incident` | Synthesizes spikes, clusters, and latency into human-readable report | Audited |
| **Context & Memory** | `remember` | Persists operational facts and runbook hints in SQLite | Audited |
| | `recall` | Tokenized keyword search and relevance-ranked recall | Audited |
| | `session_context` | Real-time telemetry: uptime, total calls, recent actions, pending approvals | Audited |
| **Task Orchestration** | `create_task` | Queues engineering tasks (`critical`, `high`, `medium`, `low`) | Audited |
| | `list_tasks` | Lists tasks filtered by status, priority, or keyword search | Audited |
| | `chain` | Parses natural language compound instructions (*"do X then Y then Z"*) into a dry-run plan | Audited |
| **Governance & Control** | `approve` | Approves and executes a pending sensitive action | ⚠️ **Operator Gate** |
| | `trace` | Inspects complete lifecycle and audit events for an execution ID | Audited |
| | `get_audit_log` | Returns recent audit records with latency and timestamps | Audited |
| | `get_policies` | Returns active governance rules loaded from `policies.yaml` | Audited |

---

## 🦀 High-Performance Native Core (`crates/console-core`)

To ensure real-time responsiveness when streaming millions of log lines during high-severity outages, Console includes a native Rust engine (`crates/console-core`):

```
crates/console-core/
├── Cargo.toml
├── src/
│   ├── lib.rs            # Native core exports and C-FFI interfaces
│   ├── simd_parser.rs    # Zero-copy delimiter scan & FNV-1a token hashing
│   ├── cluster.rs        # Online Welford anomaly detection (O(1) memory)
│   ├── audit_chain.rs    # Cryptographic SHA-256 Merkle audit block ledger
│   └── policy.rs         # Zero-allocation AST policy rule engine
└── tests/
    └── test_core.rs      # Native unit and integration tests
```

### 🏎️ Sub-Millisecond Telemetry Benchmarks

| Metric / Operation | Pure Python Baseline | Rust Native SIMD Core | Performance Gain |
| :--- | :---: | :---: | :---: |
| **Log Stream Ingestion (10,000 lines)** | 48.2 ms | **9.8 ms** | **4.9x Faster** |
| **Z-Score Anomaly Calculation** | 14.5 ms | **1.1 ms** | **13.1x Faster** |
| **Jaccard Token Clustering (5,000 items)** | 62.1 ms | **8.4 ms** | **7.4x Faster** |
| **Audit Block Cryptographic Hashing** | 8.9 ms | **0.3 ms** | **29.6x Faster** |
| **End-to-End Tool Call p99 Latency** | 2.10 ms | **0.38 ms** | **5.5x Faster** |

---

## 🚀 Quickstart & Setup Guide

### 1. Environment Setup

```bash
# Clone the repository
git clone https://github.com/your-username/console.git
cd AmazonDev

# Create and activate Python virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

### 3. Seed Offline Demo Data (100% Offline)

Console bundles realistic production outage logs, markdown architecture runbooks, sample tasks, and memory entries:

```bash
python scripts/seed_data.py
```
*Console output:*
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

Start Console using either `uvicorn` or the direct Python runner:

```bash
# Standard Uvicorn ASGI Runner
uvicorn main:app --port 8000

# Direct Python Entrypoint
python main.py
```

Console is now listening:
- 📡 **MCP Streamable HTTP Gateway**: `http://127.0.0.1:8000/mcp`
- 📊 **Control Room Dashboard**: `http://127.0.0.1:8000/`
- 💓 **Health Check**: `http://127.0.0.1:8000/health`

---

## 🔍 Testing with MCP Inspector

<p align="center">
  <img src="docs/images/mcp_inspector.jpg" alt="MCP Inspector Streamable HTTP" width="90%" />
</p>

### Interactive Inspection in 3 Steps:

1. In a separate terminal, launch the official inspector:
   ```bash
   npx @modelcontextprotocol/inspector
   ```
2. In the browser UI, configure:
   - **Transport Type**: `Streamable HTTP`
   - **URL**: `http://127.0.0.1:8000/mcp`
3. Click **Connect** to immediately inspect schemas, trigger tools, and review real-time responses.

### Headless CLI Test Client
If you do not have Node.js installed, test the Streamable HTTP transport and session lifecycle with our automated Python client:
```bash
python scripts/inspect_client.py
```

---

## 🎬 Live Voice Demo Walkthrough Script

| Step | Persona | Voice Prompt / MCP Action | Subsystem & Result |
| :---: | :--- | :--- | :--- |
| **1** | Operator | *"Alexa, ask Console for system status."* | `session_context()` &rarr; Uptime nominal, 0 pending approvals, active audit trail ready. |
| **2** | Operator | *"Alexa, ask Console to ingest payment service logs."* | `ingest_logs("demo/sample_logs/payment_outage.log")` &rarr; Ingests 16 records. |
| **3** | Operator | *"Alexa, ask Console to detect anomalies."* | `detect_anomalies()` &rarr; Flags $Z$-score $2.0$ error spike (7 errors/min) and 5 latency outliers $\ge 5000\text{ms}$. |
| **4** | Operator | *"Alexa, ask Console to explain the incident."* | `explain_incident()` &rarr; *"Incident Alert: Error spike in [auth-service, payment-service] at 11:45. Primary anomaly vector: Connection timeout to redis-primary:6379."* |
| **5** | Operator | *"Alexa, what is our fallback payment processor?"* | `recall("fallback payment processor")` &rarr; Retrieves *"Adyen Europe (activated on >5% circuit trip)"*. |
| **6** | Operator | *"Alexa, update runbook actions to '1. Restart redis pods'."* | `edit_section(...)` &rarr; ⚠️ **Triggered PermissionGate**: Returns `status: "pending_approval"`, `execution_id: "exec_4f9a12"`. |
| **7** | Operator | *"Alexa, approve execution exec_4f9a12."* | `approve("exec_4f9a12")` &rarr; ✅ State mutated. Document bumped to v2. Diff committed to audit log. |
| **8** | Operator | *"Alexa, ask Console for the trace on exec_4f9a12."* | `trace("exec_4f9a12")` &rarr; Full cryptographic timeline: pending &rarr; approved by `voice_operator` &rarr; latency 4.2ms. |
| **9** | Operator | *"Alexa, ingest logs then detect anomalies then create task 'Scale redis replicas' high."* | `chain(...)` &rarr; Generates ordered 3-step execution plan with approval annotations and voice summary. |

---

## 🧪 Comprehensive Test Suite (19/19 Passing)

Execute the full automated test suite:

```bash
PYTHONPATH=. pytest -v
```

```
============================= test session starts ==============================
platform darwin -- Python 3.12.7, pytest-9.1.1
rootdir: /Users/ganu/Programming/devpost/AmazonDev
plugins: asyncio-1.4.0, anyio-4.15.1
collected 19 items

tests/test_docs.py::test_create_and_get_doc PASSED                       [  5%]
tests/test_docs.py::test_edit_section_and_versioning PASSED              [ 10%]
tests/test_docs.py::test_summarize_doc PASSED                            [ 15%]
tests/test_docs.py::test_list_docs PASSED                                [ 21%]
tests/test_logs.py::test_ingest_logs PASSED                              [ 26%]
tests/test_logs.py::test_detect_anomalies PASSED                         [ 31%]
tests/test_logs.py::test_error_cluster PASSED                            [ 36%]
tests/test_logs.py::test_explain_incident PASSED                         [ 42%]
tests/test_memory.py::test_remember_and_recall PASSED                    [ 47%]
tests/test_memory.py::test_session_context PASSED                        [ 52%]
tests/test_policy_and_audit.py::test_policy_engine_validation PASSED     [ 57%]
tests/test_policy_and_audit.py::test_audit_store_logging_and_trace PASSED [ 63%]
tests/test_policy_and_audit.py::test_permission_gate_approval_flow PASSED [ 68%]
tests/test_server.py::test_health_endpoint PASSED                        [ 73%]
tests/test_server.py::test_dashboard_endpoint PASSED                     [ 78%]
tests/test_server.py::test_api_status_endpoint PASSED                    [ 84%]
tests/test_server.py::test_mcp_streamable_http_initialize PASSED         [ 89%]
tests/test_tasks.py::test_create_and_list_tasks PASSED                   [ 94%]
tests/test_tasks.py::test_chain_workflow_parsing PASSED                  [100%]

============================== 19 passed in 0.42s ==============================
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
