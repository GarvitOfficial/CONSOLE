from __future__ import annotations
import time
import uuid
import inspect
from typing import Any, Callable, Dict, Optional
from console.audit.audit_store import AuditStore
from console.policy.engine import PolicyEngine, PolicyViolationError

class PermissionGate:
    def __init__(
        self,
        policy_engine: Optional[PolicyEngine] = None,
        audit_store: Optional[AuditStore] = None,
    ):
        self.policy_engine = policy_engine or PolicyEngine()
        self.audit_store = audit_store or AuditStore()
        # Registry of underlying executable callables for approval resumption
        self._action_registry: Dict[str, Callable[..., Any]] = {}

    def register_callable(self, tool_name: str, func: Callable[..., Any]) -> None:
        self._action_registry[tool_name] = func

    def _summarize_result(self, result: Any) -> str:
        if isinstance(result, (dict, list)):
            text = str(result)
            return text[:150] + "..." if len(text) > 150 else text
        text = str(result)
        return text[:150] + "..." if len(text) > 150 else text

    async def execute_or_intercept(
        self,
        tool_name: str,
        func: Callable[..., Any],
        args: Dict[str, Any],
        execution_id: Optional[str] = None,
    ) -> Any:
        exec_id = execution_id or f"exec_{uuid.uuid4().hex[:8]}"
        self.register_callable(tool_name, func)

        # 1. Enforce static policies
        self.policy_engine.validate_call(tool_name, args)

        # 2. Check if tool requires approval
        if self.policy_engine.requires_approval(tool_name, args):
            reason = f"Tool '{tool_name}' is sensitive and requires explicit operator approval."
            self.audit_store.save_pending_action(exec_id, tool_name, args, reason)
            self.audit_store.log(
                execution_id=exec_id,
                tool=tool_name,
                args=args,
                result_summary="Pending approval required",
                status="pending_approval",
                latency_ms=0.0,
            )
            return {
                "status": "pending_approval",
                "execution_id": exec_id,
                "tool": tool_name,
                "requires_approval": True,
                "message": f"Action '{tool_name}' requires approval. Run approve(execution_id='{exec_id}') to execute.",
            }

        # 3. Execute with audit timing
        start_time = time.perf_counter()
        try:
            if inspect.iscoroutinefunction(func):
                result = await func(**args)
            else:
                result = func(**args)
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            summary = self._summarize_result(result)
            self.audit_store.log(
                execution_id=exec_id,
                tool=tool_name,
                args=args,
                result_summary=summary,
                status="success",
                latency_ms=latency_ms,
            )
            return result
        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            self.audit_store.log(
                execution_id=exec_id,
                tool=tool_name,
                args=args,
                result_summary=f"ERROR: {str(e)}",
                status="failed",
                latency_ms=latency_ms,
            )
            raise

    async def approve(self, execution_id: str, approver: str = "voice_operator") -> Dict[str, Any]:
        pending = self.audit_store.get_pending_action(execution_id)
        if not pending:
            return {
                "status": "not_found",
                "execution_id": execution_id,
                "message": f"No pending action found for execution_id: {execution_id}",
            }

        if pending["status"] != "pending":
            return {
                "status": "already_processed",
                "execution_id": execution_id,
                "message": f"Action was already processed with status: {pending['status']}",
            }

        tool_name = pending["tool"]
        args = pending["args"]
        func = self._action_registry.get(tool_name)
        if not func:
            return {
                "status": "handler_missing",
                "execution_id": execution_id,
                "message": f"No registered handler function for tool '{tool_name}'",
            }

        start_time = time.perf_counter()
        try:
            if inspect.iscoroutinefunction(func):
                result = await func(**args)
            else:
                result = func(**args)
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            summary = self._summarize_result(result)
            self.audit_store.update_pending_status(execution_id, "approved")
            self.audit_store.log(
                execution_id=execution_id,
                tool=tool_name,
                args=args,
                result_summary=f"Approved by {approver}: {summary}",
                status="approved",
                latency_ms=latency_ms,
                approver=approver,
            )
            return {
                "status": "approved_and_executed",
                "execution_id": execution_id,
                "tool": tool_name,
                "result": result,
            }
        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000.0
            self.audit_store.update_pending_status(execution_id, "failed")
            self.audit_store.log(
                execution_id=execution_id,
                tool=tool_name,
                args=args,
                result_summary=f"Failed after approval: {str(e)}",
                status="failed",
                latency_ms=latency_ms,
                approver=approver,
            )
            return {
                "status": "execution_failed",
                "execution_id": execution_id,
                "error": str(e),
            }

    def trace(self, execution_id: str) -> Dict[str, Any]:
        records = self.audit_store.get_trace(execution_id)
        pending = self.audit_store.get_pending_action(execution_id)
        return {
            "execution_id": execution_id,
            "chain_length": len(records),
            "pending_state": pending,
            "trace_events": records,
        }
