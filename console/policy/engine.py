from __future__ import annotations
import yaml
from pathlib import Path
from typing import Any, Dict, List, Optional
from console.config import POLICIES_PATH

DEFAULT_POLICIES: Dict[str, Any] = {
    "version": "1.0",
    "require_approval": ["edit_section", "delete_task", "drop_logs"],
    "restrictions": {
        "max_log_batch_size": 10000,
        "restricted_doc_names": [".env", "credentials", "passwords"],
    },
    "safety": {
        "enforce_audit": True,
        "allow_dry_run_override": True,
        "auto_approval_roles": [],
    },
}

class PolicyViolationError(Exception):
    """Raised when an operation violates active policies."""
    pass

class PolicyEngine:
    def __init__(self, config_path: Optional[Path | str] = None):
        self.config_path = Path(config_path or POLICIES_PATH)
        self.policies: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    self.policies = {**DEFAULT_POLICIES, **data}
            except Exception as e:
                self.policies = DEFAULT_POLICIES.copy()
        else:
            self.policies = DEFAULT_POLICIES.copy()

    def get_policies(self) -> Dict[str, Any]:
        return self.policies

    def requires_approval(self, tool_name: str, args: Optional[Dict[str, Any]] = None) -> bool:
        require_list: List[str] = self.policies.get("require_approval", [])
        return tool_name in require_list

    def validate_call(self, tool_name: str, args: Dict[str, Any]) -> None:
        """Validate whether the tool call violates any static policy restrictions."""
        restrictions = self.policies.get("restrictions", {})
        
        # Check restricted document names
        if tool_name in ("create_doc", "edit_section"):
            doc_id = str(args.get("doc_id", "")).lower()
            title = str(args.get("title", "")).lower()
            restricted_names = restrictions.get("restricted_doc_names", [])
            for restricted in restricted_names:
                if restricted in doc_id or restricted in title:
                    raise PolicyViolationError(
                        f"Policy violation: Document name contains restricted term '{restricted}'"
                    )

        # Check log batch size
        if tool_name == "ingest_logs":
            text = args.get("text") or ""
            line_count = len(text.splitlines()) if text else 0
            max_batch = restrictions.get("max_log_batch_size", 10000)
            if line_count > max_batch:
                raise PolicyViolationError(
                    f"Policy violation: Log ingest batch size ({line_count}) exceeds limit of {max_batch}"
                )
