"""Single-use approvals for a paused workflow action in the current area."""

import asyncio
import json
import secrets
import threading
import time
from collections.abc import Callable
from pathlib import Path

from core.ai_stream import is_local_policy_satisfied
from core.contracts import TutorConfig, WorkspaceConfig
from core.json_store import store_lock
from core.module_state import is_module_enabled
from core.runtime import data_root
from core.workflow_contracts import WorkflowApproval, WorkflowDefinition, WorkflowNode
from features.workflows import extra_nodes, store

_TIMEOUT_SECONDS = 120
_MAX_PENDING = 16
_PENDING: dict[str, tuple[str, WorkflowApproval, asyncio.Event, float]] = {}


def prepare(run_id: str, area: str, node_id: str, server_id: str, tool_name: str, arguments: dict[str, object], destination: dict[str, object]) -> WorkflowApproval:
    if len(_PENDING) >= _MAX_PENDING:
        raise ValueError("Too many workflows are waiting for approval.")
    approval = WorkflowApproval(
        token=secrets.token_urlsafe(24), node_id=node_id, server_id=server_id,
        tool_name=tool_name, arguments=arguments, destination=destination,
    )
    _PENDING[run_id] = (area, approval, asyncio.Event(), time.monotonic() + _TIMEOUT_SECONDS)
    return approval


def prepare_step(run_id: str, area: str, node: WorkflowNode, user_input: str, previous: str, callbacks: dict[str, object]) -> tuple[WorkflowApproval, str]:
    if node.kind == "mcp_tool":
        server, tool, arguments = extra_nodes.mcp_action(node, user_input, previous)
        resolve = callbacks.get("mcp_target")
        target = resolve(server) if callable(resolve) else {}
        if not isinstance(target, dict):
            raise ValueError("The MCP destination could not be verified.")
        preview = {"server": server, "destination": target, "tool": tool, "arguments": arguments}
    else:
        server, tool, arguments, target = "", "", {}, {}
        preview = {"workspace": area, "action": node.kind, "settings": node.config}
    text = json.dumps(preview, ensure_ascii=True, allow_nan=False, indent=2)
    return prepare(run_id, area, node.id, server, tool, arguments, target), text


def can_dispatch(wf: WorkflowDefinition, path: Path, cfg: WorkspaceConfig, config: Callable[[], WorkspaceConfig], model: TutorConfig, root: Path | None) -> bool:
    active = config()
    if active.active_dirs != cfg.active_dirs or active.strict_local_only != cfg.strict_local_only or not is_module_enabled(root or data_root(), "workflows"):
        return False
    if not is_local_policy_satisfied(active, model.provider, model.model):
        return False
    with store_lock(path):
        return any(item.nodes == wf.nodes and item.edges == wf.edges for item in store.load_workflows(path).workflows if item.id == wf.id)


def approve(run_id: str, area: str, token: str) -> bool:
    if (pending := _PENDING.get(run_id)) is None:
        return False
    bound_area, approval, event, deadline = pending
    if bound_area != area or event.is_set() or time.monotonic() >= deadline or not secrets.compare_digest(approval.token, token):
        return False
    event.set()
    return True


async def wait(run_id: str, cancelled: threading.Event) -> bool:
    _, _, event, deadline = _PENDING[run_id]
    while not cancelled.is_set():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        try:
            await asyncio.wait_for(event.wait(), timeout=min(remaining, 0.5))
            return time.monotonic() < deadline and not cancelled.is_set()
        except TimeoutError:
            continue
    return False


def discard(run_id: str) -> None:
    _PENDING.pop(run_id, None)
