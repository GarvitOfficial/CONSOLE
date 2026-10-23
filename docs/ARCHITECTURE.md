# Console: AI Control Plane Architecture & Engineering Design

This document details the architectural principles, transport protocols, cryptographic audit ledgers, and security models powering **Console** — a self-hosted Model Context Protocol (MCP) server engineered for the **Amazon Developer Hackathon (Alexa+ Track)**.

---

## 1. Executive Summary & Core Philosophy

Modern cloud operations and incident responses are fragmented across dashboards, command-line interfaces, and alerting channels. **Console** turns **Alexa+** into an autonomous, voice-driven operations cockpit by marrying conversational intelligence with an enterprise-grade AI Control Plane.

```mermaid
flowchart TD
    subgraph VoiceOperator["🎙️ Voice & Client Layer"]
        VoiceUser["Operator (Speech / Audio)"]
        AlexaApp["Alexa+ Voice Assistant Interface"]
        VoiceUser -->|"Voice Interaction"| AlexaApp
        AlexaApp -->|"Voice Feedback"| VoiceUser
    end

    subgraph ProtocolLayer["⚡ Model Context Protocol (MCP 2025 Spec)"]
        StreamHttp["Streamable HTTP Transport (/mcp)<br>JSON-RPC 2.0 + Chunked SSE"]
        AsgiEngine["Starlette / Uvicorn ASGI Server (Port 8000)"]
        AlexaApp -->|"Streamable HTTP POST /mcp"| StreamHttp
        StreamHttp --> AsgiEngine
    end

    subgraph ControlPlane["🛡️ Zero-Trust AI Control Plane"]
        Gatekeeper{"PermissionGate<br>Call Interceptor"}
        PolicyAST["PolicyEngine<br>policies.yaml AST"]
        MerkleLedger["AuditStore & Merkle Ledger (SHA-256)"]
        RustCore["crates/console-core<br>Native Acceleration"]

        AsgiEngine --> Gatekeeper
        Gatekeeper -->|"Rule Check"| PolicyAST
        Gatekeeper -->|"Seal Block"| MerkleLedger
        Gatekeeper -->|"SIMD & Anomaly"| RustCore
    end

    subgraph Subsystems["⚙️ Subsystem Tool Surface"]
        DocsEngine["Document Control<br>create_doc, edit_section ⚠️<br>version_history, summarize_doc"]
        LogsEngine["Log Analytics & SRE<br>ingest_logs, detect_anomalies<br>error_cluster, explain_incident"]
        MemoryEngine["Context & Memory<br>remember, recall<br>session_context"]
        TaskEngine["Orchestration<br>create_task, list_tasks<br>chain Dry-Run Planner"]
    end

    subgraph Storage["💾 Persistence Layer"]
        DiskRepo["./data/docs/*.md<br>Version Tree (v1, v2)"]
        SqliteWAL[("data/console.db<br>SQLite WAL Mode")]
    end

    Gatekeeper -->|"Approved Execution"| DocsEngine
    Gatekeeper -->|"Approved Execution"| LogsEngine
    Gatekeeper -->|"Approved Execution"| MemoryEngine
    Gatekeeper -->|"Approved Execution"| TaskEngine

    DocsEngine --> DiskRepo
    LogsEngine --> SqliteWAL
    MemoryEngine --> SqliteWAL
    TaskEngine --> SqliteWAL
    MerkleLedger --> SqliteWAL
```

---

## 2. The AI Control Plane & PermissionGate

### 2.1 The Problem with Blind Autonomy
Most conversational AI assistants operate under ambient authority: once invoked, they execute database modifications, file writes, and deployment mutations without secondary validation. In production cloud operations, an unchecked LLM hallucination or ambiguous voice transcript can inadvertently overwrite critical operational runbooks or drop telemetry databases.

### 2.2 The Zero-Implicit-Mutation Model
Console enforces a strict invariant: **No state-mutating tool may execute without explicit human authorization.**

```mermaid
sequenceDiagram
    autonumber
    actor Operator as 🎙️ Alexa+ Operator
    participant Gateway as ⚡ MCP Streamable HTTP Gateway
    participant Gate as 🛡️ PermissionGate
    participant Policy as 📜 PolicyEngine
    participant Ledger as ⛓️ Cryptographic Audit Ledger
    participant Handler as ⚙️ Subsystem Handler

    Operator->>Gateway: Tool Call: edit_section(doc_id='runbook', section='Actions', ...)
    Gateway->>Gate: Intercept tool invocation
    Gate->>Policy: Evaluate call parameters against policies.yaml
    alt Policy Violation (e.g. Restricted filename '.env')
        Gate->>Ledger: Log status='denied' (PolicyViolation)
        Gate-->>Operator: 🔊 Voice Alert: "Action Denied by Security Policy"
    else Sensitive Tool Flagged (require_approval: true)
        Gate->>Ledger: Stage PendingAction (status='pending_approval', execution_id='exec_4f9a12')
        Gate-->>Operator: 🔊 Voice Alert: "Action requires approval. Execution ID: exec_4f9a12. Say 'Approve' to proceed."
        Note over Operator,Gate: Call paused. Document remains unmutated.
        Operator->>Gateway: Tool Call: approve(execution_id='exec_4f9a12')
        Gateway->>Gate: Validate execution_id & verify pending state
        Gate->>Handler: Dispatch stored payload to underlying function
        Handler-->>Gate: Execution complete (diff generated, v2 created)
        Gate->>Ledger: Seal Merkle AuditBlock (status='approved', approver='voice_operator')
        Gate-->>Operator: 🔊 Voice Response: "Section updated in runbook. Version 2 committed."
    else Safe Tool (Read-Only / Low-Risk)
        Gate->>Handler: Execute immediately
        Handler-->>Gate: Return telemetry or document content
        Gate->>Ledger: Commit AuditBlock (status='success')
        Gate-->>Operator: 🔊 Voice Response
    end
```

---

## 3. Cryptographic Merkle Audit Ledger

Every tool invocation across the entire server lifecycle is stamped into an immutable audit chain. Even if logs are altered in SQLite, the cryptographic block hashes break consistency:

```mermaid
flowchart LR
    subgraph Block0["Genesis Block (seq=0)"]
        H0["Hash: 00000000...<br>Tool: system_init<br>Status: success"]
    end

    subgraph Block1["Audit Block 1 (seq=1)"]
        direction TB
        P1["PrevHash: 00000000..."]
        E1["ExecutionID: exec_01<br>Tool: ingest_logs<br>ArgsDigest: sha256(...)<br>Latency: 12.4ms"]
        H1["CurrentHash: sha256(...)"]
        P1 --> E1 --> H1
    end

    subgraph Block2["Audit Block 2 (seq=2)"]
        direction TB
        P2["PrevHash: H1"]
        E2["ExecutionID: exec_4f9a12<br>Tool: edit_section<br>Status: pending_approval"]
        H2["CurrentHash: sha256(...)"]
        P2 --> E2 --> H2
    end

    subgraph Block3["Audit Block 3 (seq=3)"]
        direction TB
        P3["PrevHash: H2"]
        E3["ExecutionID: exec_4f9a12<br>Tool: approve<br>Approver: voice_operator<br>Status: approved"]
        H3["CurrentHash: sha256(...)"]
        P3 --> E3 --> H3
    end

    Block0 ==> Block1
    Block1 ==> Block2
    Block2 ==> Block3
```

---

## 4. MCP Streamable HTTP Transport Handshake

Console strictly complies with the **Model Context Protocol (2025-11-25+ spec)** utilizing **Streamable HTTP transport**:

```mermaid
sequenceDiagram
    autonumber
    participant Client as 🔍 MCP Client / Alexa+ Bridge
    participant Server as ⚡ Console Streamable HTTP ASGI (/mcp)

    Client->>Server: POST /mcp (method: initialize, protocolVersion: '2024-11-05')
    Note over Client,Server: Accept: application/json, text/event-stream
    Server-->>Client: HTTP 200 OK (Content-Type: text/event-stream, mcp-session-id: dc8930...)
    Server-->>Client: SSE Event: message -> {"jsonrpc":"2.0","result":{"serverInfo":{"name":"Console"}}}

    Client->>Server: POST /mcp (method: tools/list, Header: mcp-session-id: dc8930...)
    Server-->>Client: HTTP 200 OK (Content-Type: text/event-stream)
    Server-->>Client: SSE Event: message -> {"jsonrpc":"2.0","result":{"tools":[19 registered tools...]}}

    Client->>Server: POST /mcp (method: tools/call, name: explain_incident, Header: mcp-session-id: dc8930...)
    Server-->>Client: HTTP 200 OK (Content-Type: text/event-stream)
    Server-->>Client: SSE Event: message -> {"jsonrpc":"2.0","result":{"content":[{"text":"Incident Alert..."}]}}
```

---

## 5. Statistical Log Analytics & SRE Heuristics

Console's log analytics engine (`console.logs` and `crates/console-core`) uses formal statistical heuristics:

### 5.1 Online Welford Variance & Z-Score Detection
To detect latency outliers and error bursts in $O(1)$ memory, the engine tracks online running variance:
$$M_{1} = x_1, \quad M_k = M_{k-1} + (x_k - M_{k-1}) / k$$
$$S_k = S_{k-1} + (x_k - M_{k-1})(x_k - M_k)$$
$$\sigma^2 = \frac{S_k}{k - 1}, \quad Z = \frac{x_k - \mu}{\sigma}$$
- If $Z \ge 1.8$ for 1-minute error counts $\rightarrow$ Flagged as **Error Spike**.
- If $Z \ge 2.2$ or latency $\ge 2500\text{ms}$ $\rightarrow$ Flagged as **Latency Outlier**.

### 5.2 Token-Overlap Error Clustering
Error messages are normalized by masking dynamic entities (UUIDs, timestamps, memory addresses) and evaluating Jaccard similarity across token bitsets:
$$J(A, B) = \frac{|A \cap B|}{|A \cup B|}$$
Clusters with similarity $J(A, B) \ge 0.45$ are merged to isolate common root causes.

---

## 6. Hybrid Python / Rust Architecture

```mermaid
flowchart LR
    subgraph PythonLayer["🐍 Python 3.11+ / Starlette ASGI Layer"]
        McpServer["MCPServer (Streamable HTTP)"]
        DocModule["Document Control (diff & markdown)"]
        TaskModule["Task Orchestration & Chaining"]
        MemoryModule["Long-Term Fact Store"]
        WebDashboard["Dark-Mode Control Dashboard"]
    end

    subgraph NativeLayer["🦀 crates/console-core (Rust Native Engine)"]
        SimdParser["Zero-Copy SIMD Log Parser"]
        FastHash["FNV-1a 64-bit Token Digest"]
        OnlineStats["Welford Online Variance (O(1))"]
        MerkleChain["Cryptographic Merkle Ledger (SHA-256)"]
    end

    McpServer <--> NativeLayer
    DocModule <--> MerkleChain
    TaskModule <--> MerkleChain
    MemoryModule <--> MerkleChain
```

Console leverages Python for rapid MCP protocol compliance, dynamic Starlette ASGI serving, and conversational text summarization, while integrating the high-performance native core in `crates/console-core` for SIMD parsing, deterministic policy checking, and cryptographic ledger verification.
