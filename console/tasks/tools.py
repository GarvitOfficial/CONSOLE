from __future__ import annotations
from typing import Any, Dict, List, Optional
from console.tasks.store import TaskStore
from console.tasks.workflow import chain_workflow

_default_task_store: Optional[TaskStore] = None

def get_task_store() -> TaskStore:
    global _default_task_store
    if _default_task_store is None:
        _default_task_store = TaskStore()
    return _default_task_store

def set_task_store(store: TaskStore) -> None:
    global _default_task_store
    _default_task_store = store

def create_task(title: str, priority: str = "medium") -> Dict[str, Any]:
    """Create a new tracked engineering task with priority (low, medium, high, critical)."""
    store = get_task_store()
    return store.create_task(title=title, priority=priority)

def list_tasks(filter: Optional[str] = None) -> List[Dict[str, Any]]:
    """List stored tasks, optionally filtered by status (pending, in_progress, completed), priority, or search term."""
    store = get_task_store()
    return store.list_tasks(filter_query=filter)

def chain(workflow_description: str) -> Dict[str, Any]:
    """Parse a compound natural language instruction (e.g. 'do X then Y then Z') into an ordered execution plan with approval tags."""
    return chain_workflow(workflow_description, dry_run=True)
