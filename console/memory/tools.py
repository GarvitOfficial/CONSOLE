from __future__ import annotations
from typing import Any, Dict, List, Optional
from console.memory.store import MemoryStore
from console.memory.session import SessionTracker

_default_store: Optional[MemoryStore] = None
_default_tracker: Optional[SessionTracker] = None

def get_memory_store() -> MemoryStore:
    global _default_store
    if _default_store is None:
        _default_store = MemoryStore()
    return _default_store

def set_memory_store(store: MemoryStore) -> None:
    global _default_store
    _default_store = store

def get_session_tracker() -> SessionTracker:
    global _default_tracker
    if _default_tracker is None:
        _default_tracker = SessionTracker()
    return _default_tracker

def set_session_tracker(tracker: SessionTracker) -> None:
    global _default_tracker
    _default_tracker = tracker

def remember(fact: str, category: str = "general") -> Dict[str, Any]:
    """Store a persistent fact, instruction, or configuration snippet into long-term memory."""
    store = get_memory_store()
    return store.remember(fact=fact, category=category)

def recall(query: str) -> List[Dict[str, Any]]:
    """Retrieve relevant memories matching a natural language or keyword query."""
    store = get_memory_store()
    return store.recall(query=query)

def session_context() -> Dict[str, Any]:
    """Inspect current session state, tool call telemetry, recent executions, and pending approvals."""
    tracker = get_session_tracker()
    return tracker.get_session_context()
