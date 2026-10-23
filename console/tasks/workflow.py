from __future__ import annotations
import re
from typing import Any, Dict, List, Optional

STEP_SPLIT_REGEX = re.compile(
    r"\s+(?:then|and\s+then|after\s+that|followed\s+by|->)\s+|\s*;\s*|\n+",
    re.IGNORECASE,
)

TOOL_MATCHERS = [
    # Document tools
    (
        re.compile(r"\b(?:create|new|write)\s+doc(?:ument)?\b", re.I),
        "create_doc",
        ["title", "content"],
    ),
    (
        re.compile(r"\b(?:edit|update)\s+section\b", re.I),
        "edit_section",
        ["doc_id", "section", "new_content"],
    ),
    (
        re.compile(r"\b(?:version\s+history|show\s+versions|doc\s+history)\b", re.I),
        "version_history",
        ["doc_id"],
    ),
    (
        re.compile(r"\b(?:summarize|summary\s+of)\s+doc(?:ument)?\b", re.I),
        "summarize_doc",
        ["doc_id"],
    ),
    (
        re.compile(r"\b(?:list|show|all)\s+docs?\b", re.I),
        "list_docs",
        [],
    ),
    # Log tools
    (
        re.compile(r"\b(?:ingest|parse|load)\s+logs?\b", re.I),
        "ingest_logs",
        ["source"],
    ),
    (
        re.compile(r"\b(?:detect|find|check)\s+anomal(?:y|ies)\b", re.I),
        "detect_anomalies",
        [],
    ),
    (
        re.compile(r"\b(?:cluster|group)\s+errors?\b", re.I),
        "error_cluster",
        [],
    ),
    (
        re.compile(r"\b(?:explain|diagnose)\s+incident\b", re.I),
        "explain_incident",
        ["time_range"],
    ),
    # Memory tools
    (
        re.compile(r"\b(?:remember|save\s+fact|store\s+memory)\b", re.I),
        "remember",
        ["fact", "category"],
    ),
    (
        re.compile(r"\b(?:recall|search\s+memory|find\s+memory)\b", re.I),
        "recall",
        ["query"],
    ),
    (
        re.compile(r"\b(?:session\s+context|system\s+status|health\s+check)\b", re.I),
        "session_context",
        [],
    ),
    # Task tools
    (
        re.compile(r"\b(?:create|add|new)\s+task\b", re.I),
        "create_task",
        ["title", "priority"],
    ),
    (
        re.compile(r"\b(?:list|show)\s+tasks?\b", re.I),
        "list_tasks",
        ["filter"],
    ),
    # Control Plane tools
    (
        re.compile(r"\b(?:approve|confirm)\b", re.I),
        "approve",
        ["execution_id"],
    ),
    (
        re.compile(r"\b(?:trace|audit\s+trace)\b", re.I),
        "trace",
        ["execution_id"],
    ),
]

def parse_step(step_text: str, step_index: int) -> Dict[str, Any]:
    cleaned = step_text.strip()
    identified_tool = "unknown"
    inferred_args: Dict[str, Any] = {}

    for pattern, tool_name, expected_params in TOOL_MATCHERS:
        if pattern.search(cleaned):
            identified_tool = tool_name
            break

    # Extract quoted strings
    quotes = re.findall(r"['\"](.*?)['\"]", cleaned)

    if identified_tool == "create_doc":
        if quotes:
            inferred_args["title"] = quotes[0]
            inferred_args["content"] = quotes[1] if len(quotes) > 1 else "Auto-generated document draft."
        else:
            inferred_args["title"] = "Incident Overview"
            inferred_args["content"] = "Initial documentation generated from workflow."

    elif identified_tool == "create_task":
        prio = "medium"
        for p in ["critical", "high", "medium", "low"]:
            if re.search(rf"\b{p}\b", cleaned, re.I):
                prio = p
                break
        inferred_args["priority"] = prio
        inferred_args["title"] = quotes[0] if quotes else re.sub(r"^(?:create|add|new)\s+task\s*", "", cleaned, flags=re.I)

    elif identified_tool == "ingest_logs":
        # Look for file path or quote
        path_match = re.search(r"(\S+\.log|\S+/\S+)", cleaned)
        inferred_args["source"] = quotes[0] if quotes else (path_match.group(1) if path_match else "./demo/sample_logs/payment_outage.log")

    elif identified_tool == "edit_section":
        inferred_args["doc_id"] = quotes[0] if quotes else "incident_doc"
        inferred_args["section"] = quotes[1] if len(quotes) > 1 else "Action Items"
        inferred_args["new_content"] = quotes[2] if len(quotes) > 2 else "Updated operational steps."

    elif identified_tool == "summarize_doc":
        inferred_args["doc_id"] = quotes[0] if quotes else "incident_doc"

    elif identified_tool == "recall":
        inferred_args["query"] = quotes[0] if quotes else re.sub(r"^(?:recall|search\s+memory)\s*", "", cleaned, flags=re.I)

    elif identified_tool == "remember":
        inferred_args["fact"] = quotes[0] if quotes else cleaned
        inferred_args["category"] = "workflow"

    elif identified_tool == "trace":
        exec_match = re.search(r"\b(exec_[a-zA-Z0-9_]+)\b", cleaned)
        inferred_args["execution_id"] = exec_match.group(1) if exec_match else (quotes[0] if quotes else "exec_latest")

    elif identified_tool == "approve":
        exec_match = re.search(r"\b(exec_[a-zA-Z0-9_]+)\b", cleaned)
        inferred_args["execution_id"] = exec_match.group(1) if exec_match else (quotes[0] if quotes else "exec_latest")

    requires_approval = identified_tool in ("edit_section", "delete_task", "drop_logs")

    return {
        "step_number": step_index,
        "raw_instruction": cleaned,
        "tool": identified_tool,
        "inferred_args": inferred_args,
        "requires_approval": requires_approval,
        "dry_run": True,
    }

def chain_workflow(workflow_description: str, dry_run: bool = True) -> Dict[str, Any]:
    raw_steps = [s.strip() for s in STEP_SPLIT_REGEX.split(workflow_description) if s.strip()]
    if not raw_steps:
        raw_steps = [workflow_description.strip()]

    execution_plan = []
    for idx, step_text in enumerate(raw_steps, start=1):
        plan_step = parse_step(step_text, idx)
        plan_step["dry_run"] = dry_run
        execution_plan.append(plan_step)

    # Voice readout generation
    voice_lines = [f"I parsed your workflow into {len(execution_plan)} sequential steps."]
    for step in execution_plan:
        tool_label = step["tool"].replace("_", " ")
        approval_note = " (note: this will require your approval)" if step["requires_approval"] else ""
        voice_lines.append(f"Step {step['step_number']}: Execute {tool_label}{approval_note}.")

    return {
        "workflow": workflow_description,
        "dry_run": dry_run,
        "total_steps": len(execution_plan),
        "execution_plan": execution_plan,
        "voice_summary": " ".join(voice_lines),
    }
