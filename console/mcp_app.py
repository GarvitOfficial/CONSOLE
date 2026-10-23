from __future__ import annotations
import inspect
from functools import wraps
from typing import Any, Callable, Dict, List, Optional

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette
from starlette.responses import HTMLResponse, JSONResponse
from starlette.routing import Route

from console.config import DATABASE_PATH, DOCS_DIR, POLICIES_PATH
from console.db import init_db
from console.policy.engine import PolicyEngine
from console.audit.audit_store import AuditStore
from console.audit.gate import PermissionGate
from console.docs.store import DocStore
from console.docs.tools import (
    create_doc as _raw_create_doc,
    edit_section as _raw_edit_section,
    version_history as _raw_version_history,
    summarize_doc as _raw_summarize_doc,
    list_docs as _raw_list_docs,
    set_doc_store,
)
from console.logs.analyzer import LogAnalyzer
from console.logs.tools import (
    ingest_logs as _raw_ingest_logs,
    detect_anomalies as _raw_detect_anomalies,
    error_cluster as _raw_error_cluster,
    explain_incident as _raw_explain_incident,
    set_log_analyzer,
)
from console.memory.store import MemoryStore
from console.memory.session import SessionTracker
from console.memory.tools import (
    remember as _raw_remember,
    recall as _raw_recall,
    session_context as _raw_session_context,
    set_memory_store,
    set_session_tracker,
)
from console.tasks.store import TaskStore
from console.tasks.tools import (
    create_task as _raw_create_task,
    list_tasks as _raw_list_tasks,
    chain as _raw_chain,
    set_task_store,
)

# 1. Initialize DB and core control plane instances
init_db(DATABASE_PATH)
policy_engine = PolicyEngine(POLICIES_PATH)
audit_store = AuditStore(str(DATABASE_PATH))
gate = PermissionGate(policy_engine, audit_store)
session_tracker = SessionTracker(str(DATABASE_PATH))

# Wire subsystem stores to database/disk
doc_store = DocStore(DOCS_DIR)
set_doc_store(doc_store)

log_analyzer = LogAnalyzer(str(DATABASE_PATH))
set_log_analyzer(log_analyzer)

memory_store = MemoryStore(str(DATABASE_PATH))
set_memory_store(memory_store)
set_session_tracker(session_tracker)

task_store = TaskStore(str(DATABASE_PATH))
set_task_store(task_store)

# 2. Initialize MCPServer instance
mcp_server = MCPServer(
    name="Console",
    instructions="Console: Alexa+ Voice-Driven AI Control Plane (Streamable HTTP Transport).",
    version="1.0.0",
)

def protected_tool(tool_name: str, raw_callable: Callable[..., Any]):
    """Decorator ensuring all tool executions pass through the Audit & Permission Gate."""
    gate.register_callable(tool_name, raw_callable)

    def decorator(fn: Callable[..., Any]):
        @wraps(fn)
        async def wrapper(*args, **kwargs):
            session_tracker.record_call(tool_name)
            # Map positional args to kwargs if any
            sig = inspect.signature(fn)
            bound = sig.bind(*args, **kwargs)
            bound.apply_defaults()
            return await gate.execute_or_intercept(tool_name, raw_callable, bound.arguments)
        return wrapper
    return decorator


# ==============================================================================
# 1. DOCUMENT CONTROL TOOLS
# ==============================================================================

@mcp_server.tool()
@protected_tool("create_doc", _raw_create_doc)
def create_doc(title: str, content: str, doc_id: str = "") -> Dict[str, Any]:
    """Create a new versioned markdown document in the repository."""
    return _raw_create_doc(title=title, content=content, doc_id=doc_id or None)


@mcp_server.tool()
@protected_tool("edit_section", _raw_edit_section)
def edit_section(doc_id: str, section: str, new_content: str) -> Dict[str, Any]:
    """Edit an existing section or append a new section, creating a new version. (Sensitive - Requires Voice/Operator Approval)."""
    return _raw_edit_section(doc_id=doc_id, section=section, new_content=new_content)


@mcp_server.tool()
@protected_tool("version_history", _raw_version_history)
def version_history(doc_id: str) -> Dict[str, Any]:
    """Retrieve the full version history and diff summaries for a document."""
    return _raw_version_history(doc_id=doc_id)


@mcp_server.tool()
@protected_tool("summarize_doc", _raw_summarize_doc)
def summarize_doc(doc_id: str) -> Dict[str, Any]:
    """Summarize a document using pure Python key-point extraction."""
    return _raw_summarize_doc(doc_id=doc_id)


@mcp_server.tool()
@protected_tool("list_docs", _raw_list_docs)
def list_docs() -> List[Dict[str, Any]]:
    """List all available documents along with their metadata and version counts."""
    return _raw_list_docs()


# ==============================================================================
# 2. LOG ANALYSIS TOOLS
# ==============================================================================

@mcp_server.tool()
@protected_tool("ingest_logs", _raw_ingest_logs)
def ingest_logs(source: str) -> Dict[str, Any]:
    """Ingest log records from a raw text payload or file path into the analytics store."""
    return _raw_ingest_logs(source=source)


@mcp_server.tool()
@protected_tool("detect_anomalies", _raw_detect_anomalies)
def detect_anomalies() -> Dict[str, Any]:
    """Detect operational anomalies: error spikes, repeated error bursts, and latency outliers using statistical heuristics."""
    return _raw_detect_anomalies()


@mcp_server.tool()
@protected_tool("error_cluster", _raw_error_cluster)
def error_cluster() -> List[Dict[str, Any]]:
    """Group similar error messages into clusters using token-overlap similarity analysis."""
    return _raw_error_cluster()


@mcp_server.tool()
@protected_tool("explain_incident", _raw_explain_incident)
def explain_incident(time_range: str = "") -> Dict[str, Any]:
    """Synthesize detected anomalies and error clusters into a voice-friendly, human-readable incident explanation."""
    return _raw_explain_incident(time_range=time_range or None)


# ==============================================================================
# 3. CONTEXT / MEMORY TOOLS
# ==============================================================================

@mcp_server.tool()
@protected_tool("remember", _raw_remember)
def remember(fact: str, category: str = "general") -> Dict[str, Any]:
    """Store a persistent fact, instruction, or configuration snippet into long-term memory."""
    return _raw_remember(fact=fact, category=category)


@mcp_server.tool()
@protected_tool("recall", _raw_recall)
def recall(query: str) -> List[Dict[str, Any]]:
    """Retrieve relevant memories matching a natural language or keyword query."""
    return _raw_recall(query=query)


@mcp_server.tool()
@protected_tool("session_context", _raw_session_context)
def session_context() -> Dict[str, Any]:
    """Inspect current session state, tool call telemetry, recent executions, and pending approvals."""
    return _raw_session_context()


# ==============================================================================
# 4. TASK ORCHESTRATION TOOLS
# ==============================================================================

@mcp_server.tool()
@protected_tool("create_task", _raw_create_task)
def create_task(title: str, priority: str = "medium") -> Dict[str, Any]:
    """Create a new tracked engineering task with priority (low, medium, high, critical)."""
    return _raw_create_task(title=title, priority=priority)


@mcp_server.tool()
@protected_tool("list_tasks", _raw_list_tasks)
def list_tasks(filter: str = "") -> List[Dict[str, Any]]:
    """List stored tasks, optionally filtered by status (pending, in_progress, completed), priority, or search term."""
    return _raw_list_tasks(filter=filter or None)


@mcp_server.tool()
@protected_tool("chain", _raw_chain)
def chain(workflow_description: str) -> Dict[str, Any]:
    """Parse a compound natural language instruction (e.g. 'do X then Y then Z') into an ordered execution plan with approval tags."""
    return _raw_chain(workflow_description=workflow_description)


# ==============================================================================
# 5. AI CONTROL PLANE TOOLS
# ==============================================================================

@mcp_server.tool()
async def approve(execution_id: str) -> Dict[str, Any]:
    """Approve and execute a pending sensitive action flagged by the AI Control Plane."""
    session_tracker.record_call("approve")
    return await gate.approve(execution_id=execution_id, approver="voice_operator")


@mcp_server.tool()
def trace(execution_id: str) -> Dict[str, Any]:
    """Retrieve the full audit trace and lifecycle history for a given execution ID."""
    session_tracker.record_call("trace")
    return gate.trace(execution_id=execution_id)


@mcp_server.tool()
def get_audit_log(limit: int = 25) -> List[Dict[str, Any]]:
    """Retrieve the most recent audit records from the AI Control Plane."""
    session_tracker.record_call("get_audit_log")
    return audit_store.get_recent_logs(limit=limit)


@mcp_server.tool()
def get_policies() -> Dict[str, Any]:
    """Retrieve active governance policies loaded by the PolicyEngine."""
    session_tracker.record_call("get_policies")
    return policy_engine.get_policies()


# ==============================================================================
# WEB / DASHBOARD ROUTES & ASGI APPLICATION FACTORY
# ==============================================================================

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Console &mdash; Alexa+ Voice AI Control Plane</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg-primary: #07090e;
      --bg-surface: #0e131f;
      --bg-card: rgba(18, 24, 38, 0.75);
      --border-card: rgba(56, 189, 248, 0.15);
      --border-glow: rgba(56, 189, 248, 0.4);
      --accent-cyan: #38bdf8;
      --accent-purple: #a855f7;
      --accent-emerald: #10b981;
      --accent-amber: #f59e0b;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background-color: var(--bg-primary);
      background-image: 
        radial-gradient(at 0% 0%, rgba(56, 189, 248, 0.12) 0px, transparent 50%),
        radial-gradient(at 100% 100%, rgba(168, 85, 247, 0.12) 0px, transparent 50%);
      color: var(--text-main);
      font-family: 'Outfit', sans-serif;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
    }
    header {
      padding: 1.5rem 2.5rem;
      border-bottom: 1px solid var(--border-card);
      display: flex;
      justify-content: space-between;
      align-items: center;
      backdrop-filter: blur(12px);
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 1rem;
    }
    .brand-icon {
      width: 42px;
      height: 42px;
      background: linear-gradient(135deg, var(--accent-cyan), var(--accent-purple));
      border-radius: 12px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 1.4rem;
      font-weight: 800;
      color: #fff;
      box-shadow: 0 0 20px rgba(56, 189, 248, 0.35);
    }
    .brand h1 { font-size: 1.4rem; font-weight: 700; letter-spacing: -0.02em; }
    .brand p { font-size: 0.85rem; color: var(--text-muted); }
    .badge {
      padding: 0.4rem 0.9rem;
      border-radius: 9999px;
      font-size: 0.75rem;
      font-weight: 600;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      display: inline-flex;
      align-items: center;
      gap: 0.5rem;
      background: rgba(16, 185, 129, 0.12);
      border: 1px solid rgba(16, 185, 129, 0.3);
      color: var(--accent-emerald);
    }
    .pulse {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: var(--accent-emerald);
      box-shadow: 0 0 10px var(--accent-emerald);
      animation: pulseAnim 2s infinite;
    }
    @keyframes pulseAnim {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.4; transform: scale(1.3); }
    }
    main {
      padding: 2.5rem;
      flex: 1;
      max-width: 1400px;
      margin: 0 auto;
      width: 100%;
    }
    .hero {
      margin-bottom: 2.5rem;
    }
    .hero h2 {
      font-size: 2.2rem;
      font-weight: 800;
      margin-bottom: 0.5rem;
      background: linear-gradient(to right, #fff, #cbd5e1);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
    .hero p { color: var(--text-muted); font-size: 1.05rem; max-width: 700px; }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 1.5rem;
      margin-bottom: 2rem;
    }
    .card {
      background: var(--bg-card);
      border: 1px solid var(--border-card);
      border-radius: 16px;
      padding: 1.5rem;
      backdrop-filter: blur(8px);
      transition: transform 0.2s, border-color 0.2s, box-shadow 0.2s;
    }
    .card:hover {
      transform: translateY(-2px);
      border-color: var(--border-glow);
      box-shadow: 0 8px 30px rgba(0, 0, 0, 0.4);
    }
    .card-title {
      font-size: 1rem;
      font-weight: 600;
      color: var(--text-main);
      display: flex;
      align-items: center;
      gap: 0.6rem;
      margin-bottom: 1rem;
    }
    .tool-list {
      list-style: none;
      display: flex;
      flex-direction: column;
      gap: 0.6rem;
    }
    .tool-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0.6rem 0.8rem;
      background: rgba(14, 19, 31, 0.6);
      border: 1px solid rgba(255, 255, 255, 0.05);
      border-radius: 8px;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.82rem;
    }
    .tag-sensitive {
      font-size: 0.68rem;
      padding: 0.2rem 0.5rem;
      background: rgba(245, 158, 11, 0.15);
      border: 1px solid rgba(245, 158, 11, 0.3);
      color: var(--accent-amber);
      border-radius: 4px;
      font-weight: 600;
    }
    .tag-safe {
      font-size: 0.68rem;
      padding: 0.2rem 0.5rem;
      background: rgba(56, 189, 248, 0.12);
      border: 1px solid rgba(56, 189, 248, 0.25);
      color: var(--accent-cyan);
      border-radius: 4px;
      font-weight: 600;
    }
    .console-box {
      background: #05070b;
      border: 1px solid rgba(255, 255, 255, 0.08);
      border-radius: 12px;
      padding: 1.2rem;
      font-family: 'JetBrains Mono', monospace;
      font-size: 0.85rem;
      color: #38bdf8;
      overflow-x: auto;
      line-height: 1.6;
    }
    footer {
      border-top: 1px solid var(--border-card);
      padding: 1.5rem 2.5rem;
      display: flex;
      justify-content: space-between;
      color: var(--text-muted);
      font-size: 0.85rem;
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <div class="brand-icon">&#x26A1;</div>
      <div>
        <h1>Console AI Control Plane</h1>
        <p>Amazon Developer Hackathon &bull; Alexa+ Voice Command Center</p>
      </div>
    </div>
    <div class="badge">
      <span class="pulse"></span>
      Streamable HTTP Active
    </div>
  </header>

  <main>
    <section class="hero">
      <h2>Voice-Driven Operational Control Plane</h2>
      <p>Self-hosted Model Context Protocol (MCP) server turning Alexa+ into an autonomous DevOps command center with document control, statistical log analytics, persistent memory, and cryptographic audit gating.</p>
    </section>

    <div class="grid">
      <div class="card">
        <div class="card-title">&#128220; Document Control</div>
        <ul class="tool-list">
          <li class="tool-item"><span>create_doc</span><span class="tag-safe">AUDITED</span></li>
          <li class="tool-item"><span>edit_section</span><span class="tag-sensitive">APPROVAL GATE</span></li>
          <li class="tool-item"><span>version_history</span><span class="tag-safe">AUDITED</span></li>
          <li class="tool-item"><span>summarize_doc</span><span class="tag-safe">AUDITED</span></li>
          <li class="tool-item"><span>list_docs</span><span class="tag-safe">AUDITED</span></li>
        </ul>
      </div>

      <div class="card">
        <div class="card-title">&#128200; Log Analysis &amp; SRE</div>
        <ul class="tool-list">
          <li class="tool-item"><span>ingest_logs</span><span class="tag-safe">AUDITED</span></li>
          <li class="tool-item"><span>detect_anomalies</span><span class="tag-safe">Z-SCORE MATH</span></li>
          <li class="tool-item"><span>error_cluster</span><span class="tag-safe">TOKEN OVERLAP</span></li>
          <li class="tool-item"><span>explain_incident</span><span class="tag-safe">VOICE SYNTHESIS</span></li>
        </ul>
      </div>

      <div class="card">
        <div class="card-title">&#129504; Memory &amp; Context</div>
        <ul class="tool-list">
          <li class="tool-item"><span>remember</span><span class="tag-safe">AUDITED</span></li>
          <li class="tool-item"><span>recall</span><span class="tag-safe">RANKED SEARCH</span></li>
          <li class="tool-item"><span>session_context</span><span class="tag-safe">HEALTH &amp; METRICS</span></li>
        </ul>
      </div>

      <div class="card">
        <div class="card-title">&#9881; Orchestration &amp; Control Plane</div>
        <ul class="tool-list">
          <li class="tool-item"><span>create_task</span><span class="tag-safe">PRIORITY QUEUE</span></li>
          <li class="tool-item"><span>chain</span><span class="tag-safe">DRY-RUN PLANNER</span></li>
          <li class="tool-item"><span>approve</span><span class="tag-sensitive">OPERATOR GATE</span></li>
          <li class="tool-item"><span>trace</span><span class="tag-safe">AUDIT TRACE</span></li>
        </ul>
      </div>
    </div>

    <div class="card" style="margin-bottom: 2rem;">
      <div class="card-title">&#127911; MCP Inspector &amp; Alexa+ Voice Connection Guide</div>
      <div class="console-box">
        # 1. Start Server via Streamable HTTP:<br>
        $ uvicorn main:app --port 8000<br><br>
        # 2. Test with Official MCP Inspector:<br>
        $ npx @modelcontextprotocol/inspector<br>
        &gt; Transport: Streamable HTTP<br>
        &gt; URL: http://127.0.0.1:8000/mcp<br><br>
        # 3. Example Alexa+ Voice Commands:<br>
        &bull; "Alexa, ask Console to ingest payment service logs."<br>
        &bull; "Alexa, ask Console to explain the recent incident."<br>
        &bull; "Alexa, ask Console to update runbook actions (triggers approval flow)."<br>
        &bull; "Alexa, ask Console to approve execution exec_a92f01."
      </div>
    </div>
  </main>

  <footer>
    <div>Console MCP Server &bull; Alexa+ Voice AI Control Plane</div>
    <div>Streamable HTTP Transport &bull; SQLite Audit Engine</div>
  </footer>
</body>
</html>
"""

def create_asgi_app() -> Starlette:
    """Build the production Starlette ASGI app combining Streamable HTTP MCP and Web Dashboard."""
    # Custom routes for the dashboard and health checks
    custom_routes = [
        Route("/", endpoint=lambda req: HTMLResponse(DASHBOARD_HTML)),
        Route(
            "/health",
            endpoint=lambda req: JSONResponse(
                {
                    "status": "healthy",
                    "server": "Console",
                    "version": "1.0.0",
                    "transport": "Streamable HTTP",
                    "mcp_endpoint": "/mcp",
                }
            ),
        ),
        Route(
            "/api/status",
            endpoint=lambda req: JSONResponse(session_tracker.get_session_context()),
        ),
    ]

    sec_settings = TransportSecuritySettings(
        enable_dns_rebinding_protection=False,
        allowed_hosts=["*"],
        allowed_origins=["*"],
    )

    app = mcp_server.streamable_http_app(
        streamable_http_path="/mcp",
        transport_security=sec_settings,
    )
    for r in custom_routes:
        app.routes.append(r)
    return app
