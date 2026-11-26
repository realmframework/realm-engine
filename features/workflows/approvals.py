"""Single-use approvals for a paused workflow action in the current area."""

import asyncio
import secrets
import threading
import time

from core.workflow_contracts import WorkflowApproval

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
