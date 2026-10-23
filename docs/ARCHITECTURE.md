# Console: AI Control Plane Architecture & Engineering Design

This document details the architectural principles, transport protocols, and security enforcement models powering **Console** — a self-hosted Model Context Protocol (MCP) server engineered for the **Amazon Developer Hackathon (Alexa+ Track)**.

---

## 1. Executive Summary & Design Vision

Modern cloud operations and incident responses are fragmented across dashboards, command-line interfaces, and alerting channels. **Console** turns **Alexa+** into an autonomous, voice-driven operations cockpit by marrying conversational intelligence with an enterprise-grade AI Control Plane.

```
       +-------------------------------------------------------------+
       |             Alexa+ Conversational Voice Client              |
       |       "Alexa, ask Console to explain the recent incident"   |
       +------------------------------+------------------------------+
                                      | Streamable HTTP Transport
                                      | (JSON-RPC 2.0 / SSE stream)
                                      v
       +-------------------------------------------------------------+
       |                    Console ASGI Gateway                     |
       |             (FastAPI / Starlette + Uvicorn)                 |
       |                                                             |
       |  +-------------------------------------------------------+  |
       |  |                   AI CONTROL PLANE                    |  |
       |  |  [PolicyEngine] <--> [PermissionGate] <-> [AuditStore]|  |
       |  +---------------------------+---------------------------+  |
       |                              | Safe Execution               |
       |         +--------------------+--------------------+         |
       |         |                    |                    |         |
       |         v                    v                    v         |
       |   [Document Control]   [Log Analysis]     [Task & Memory]   |
       |   - Versioning (v1,v2) - Z-Score Outliers - Facts & Recall  |
       |   - Offline Summary    - Error Clustering - Chained Workflows
       +---------+--------------------+--------------------+---------+
                 |                    |                    |
                 v                    v                    v
         [./data/docs/*.md]   [SQLite WAL Engine]  [Audit & Logs DB]
```

---

## 2. Core Control Plane Subsystems

### 2.1 The AI Control Plane (Policy & Audit)
Every incoming MCP tool call must traverse a two-tiered security barrier before touching system state:

1. **PolicyEngine (`policies.yaml`)**:
   - Parses organizational guardrails:
     - Sensitive tools requiring explicit human approval (`require_approval: [edit_section, delete_task, drop_logs]`).
     - Restricted resource paths and names (e.g. blocking operations targeting `.env`, `credentials`, `passwords`).
     - Parameter bounds (e.g. max log batch sizes).

2. **PermissionGate & Approval Lifecycle**:
   - When a call targets a sensitive tool:
     - An ephemeral `execution_id` (e.g., `exec_a9f2bc`) is minted.
     - The call payload and execution arguments are staged in SQLite `pending_actions`.
     - An audit entry with status `pending_approval` is committed.
     - A voice response informs Alexa+: *"Action 'edit_section' requires approval. Run approve(execution_id='exec_a9f2bc') to execute."*
   - When the operator issues `"approve(execution_id='exec_a9f2bc')"`, the pending action is resurrected, dispatched to the handler, marked `approved`, and the outcome is audited.

3. **AuditStore & Trace**:
   - All tool invocations record:
     - `execution_id`, `tool`, `args_json`, `result_summary`, `latency_ms`, `timestamp`, `status`, `approver`.
   - Tool `trace(execution_id)` provides end-to-end provenance of approval chains and execution latency.

```mermaid
sequenceDiagram
    autonumber
    actor Operator as Alexa+ / Operator
    participant MCP as MCP Streamable HTTP Gateway
    participant Gate as PermissionGate
    participant Policy as PolicyEngine
    participant Audit as SQLite AuditStore
    participant Subsys as Subsystem Tool Handler

    Operator->>MCP: Call tool (e.g. edit_section)
    MCP->>Gate: Intercept call
    Gate->>Policy: Validate static policies & check require_approval
    alt Tool requires approval
        Gate->>Audit: Save pending action & log status='pending_approval'
        Gate-->>Operator: Return status='pending_approval' with execution_id
        Operator->>MCP: approve(execution_id)
        MCP->>Gate: Execute approved action
        Gate->>Subsys: Invoke tool handler
        Subsys-->>Gate: Result
        Gate->>Audit: Log status='approved' with latency & result
        Gate-->>Operator: Return final result
    else Safe Tool (Read-only or Low-risk)
        Gate->>Subsys: Invoke tool handler directly
        Subsys-->>Gate: Result
        Gate->>Audit: Log status='success'
        Gate-->>Operator: Return result
    end
```

---

## 3. Tool Surfaces & Engineering Specifications

### 3.1 Document Control (`console.docs`)
- **Versioned Markdown Storage**:
  - Main files stored at `./data/docs/{doc_id}.md`.
  - Immutable version snapshots archived at `./data/docs/versions/{doc_id}/v{version}.md`.
- **Atomic Section Editing**:
  - Regular-expression heading locator finds the target markdown section, replaces the content, increments version, and calculates line diffs via Python's standard `difflib`.
- **Pure Python Summarizer**:
  - Implements frequency-weighted sentence ranking without external API dependencies.
  - Generates executive synopsis, key takeaway bullet points, and top keywords offline in <10ms.

### 3.2 Log Analysis & Statistical Heuristics (`console.logs`)
- **Multi-Format Ingestion**:
  - Parses ISO-8601 timestamps, bracketed log levels, service identifiers, and latency metrics (`(latency=5020ms)`).
- **Z-Score Anomaly Detection**:
  - Error spikes: Bins errors into time windows and calculates mean ($\mu$) and standard deviation ($\sigma$). Windows with $Z = \frac{count - \mu}{\sigma} \ge 1.8$ are flagged as critical spikes.
  - Latency outliers: Evaluates latency distribution and isolates requests exceeding $Z \ge 2.2$ or $\ge 2500\text{ms}$.
- **Token-Overlap Error Clustering**:
  - Strips dynamic variables (UUIDs, timestamps, numbers, memory addresses) and calculates token Jaccard similarity:
    $$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$
  - Groups related error messages into clusters to isolate root causes.
- **Incident Explainer**:
  - Correlates spikes, latency outliers, and dominant error clusters into a voice-synthesized, human-readable narrative.

### 3.3 Context & Long-Term Memory (`console.memory`)
- **Persistent Facts**:
  - Stores operational facts, infrastructure mappings, and runbook hints in SQLite with categories.
- **Ranked Keyword Recall**:
  - Tokenizes queries and scores memories using keyword overlap and exact substring boosting.
- **Session Telemetry**:
  - `session_context()` aggregates tool execution counts, process uptime, pending approvals count, and recent action audits.

### 3.4 Task Orchestration & Workflow Chaining (`console.tasks`)
- **Priority Queue**:
  - Stores engineering tasks with priorities: `critical`, `high`, `medium`, `low`.
- **Compound Workflow Parsing (`chain`)**:
  - Deconstructs complex instructions like *"ingest logs from 'payment.log' then detect anomalies then explain incident"* into an ordered execution graph.
  - Automatically flags approval-gated steps and outputs an Alexa-friendly voice readout script.

---

## 4. MCP Protocol & Streamable HTTP Transport

Console complies with the **MCP 2025 specification** using **Streamable HTTP transport**:
- **Transport Endpoint**: `POST /mcp` with `Accept: application/json, text/event-stream`.
- **Server Initialization**: Handles `initialize`, `tools/list`, and `tools/call`.
- **Lifespan Management**: Integrated with Starlette ASGI lifespan handlers.
- **Security**: Configured for local loopback rebinding protection with extensible host controls.

---

## 5. Offline & Self-Contained Reliability

Console is designed with zero external SaaS dependencies:
- Database: Embedded SQLite with Write-Ahead Logging (WAL) mode for concurrency.
- Storage: Local filesystem markdown repository.
- NLP / Algorithms: Pure standard library Python (difflib, math, re, collections).
- Complete offline demo data bundled under `demo/`.
