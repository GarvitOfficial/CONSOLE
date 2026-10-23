from __future__ import annotations
from typing import Any, Dict, List, Optional
from console.docs.store import DocStore
from console.docs.summarizer import summarize_text

_default_store: Optional[DocStore] = None

def get_doc_store() -> DocStore:
    global _default_store
    if _default_store is None:
        _default_store = DocStore()
    return _default_store

def set_doc_store(store: DocStore) -> None:
    global _default_store
    _default_store = store

def create_doc(title: str, content: str, doc_id: Optional[str] = None) -> Dict[str, Any]:
    """Create a new versioned markdown document in the repository."""
    store = get_doc_store()
    return store.create_doc(title=title, content=content, doc_id=doc_id)

def edit_section(doc_id: str, section: str, new_content: str) -> Dict[str, Any]:
    """Edit an existing section or append a section to a document, creating a new version."""
    store = get_doc_store()
    return store.edit_section(doc_id=doc_id, section=section, new_content=new_content)

def version_history(doc_id: str) -> Dict[str, Any]:
    """Retrieve the full version history and diff summaries for a document."""
    store = get_doc_store()
    return store.version_history(doc_id=doc_id)

def summarize_doc(doc_id: str) -> Dict[str, Any]:
    """Summarize a document using pure Python key-point extraction."""
    store = get_doc_store()
    doc = store.get_doc(doc_id)
    if not doc:
        return {"error": f"Document '{doc_id}' not found", "doc_id": doc_id}
    summary = summarize_text(doc["content"])
    return {
        "doc_id": doc_id,
        "title": doc["title"],
        "version": doc["version"],
        **summary,
    }

def list_docs() -> List[Dict[str, Any]]:
    """List all available documents along with their metadata and version counts."""
    store = get_doc_store()
    return store.list_docs()
