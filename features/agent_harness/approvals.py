"""Single-use, call-bound, area-bound approval tokens for paused Agent Harness actions."""

from __future__ import annotations

import asyncio
import hmac
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core import autonomy
from features.agent_harness import dispatch

_PENDING: dict[str, tuple[asyncio.Event, dict[str, Any]]] = {}


def evaluate_tool_gate(
    root: Path,
    active_cwd: Path,
    agent_id: str,
    cname: str,
    tier: autonomy.ActionTier,
    cargs: dict[str, object],
    callbacks: dict[str, Callable[..., object]],
) -> tuple[dict[str, object], dict[str, object], dict[str, object] | None, str | None]:
    gate: dict[str, object] = dict(autonomy.evaluate_action(autonomy.load_autonomy_state(root), tier, agent_id=agent_id, explicit_approval=False))
    expected_target: dict[str, object] | None = None
    if cname in {"run_command", "git_commit", "mcp_tool"}:
        gate.update(allowed=False, needs_approval=True, reason="This action requires explicit approval.")
    if cname == "mcp_tool" and callable(resolver := callbacks.get("mcp_target")):
        try:
            raw_target = resolver(str(cargs.get("server_id") or ""))
            expected_target = dict(raw_target) if isinstance(raw_target, dict) else None
        except ValueError as exc:
            return gate, cargs, None, str(exc)
    if cname == "run_verification":
        preset = dispatch.verification_preset(active_cwd, str(cargs.get("preset_id") or ""))
        if preset is None:
            return gate, cargs, None, "Verification preset is unavailable."
        cargs = {"preset_id": preset["id"], "command": preset["command"], "workspace": str(active_cwd)}
        gate.update(allowed=False, needs_approval=True, reason="Verification runs code from this workspace.")
    return gate, cargs, expected_target, None


def prepare(run_id: str, call_id: str, area: str, expected_target: dict[str, object] | None = None) -> tuple[asyncio.Event, dict[str, Any], str]:
    token = secrets.token_urlsafe(24)
    ev = asyncio.Event()
    holder: dict[str, Any] = {
        "approved": False,
        "resolved": False,
        "call_id": call_id,
        "area": area,
        "token": token,
        "expected_target": expected_target,
    }
    _PENDING[run_id] = (ev, holder)
    return ev, holder, token


def resolve(run_id: str, approved: bool, *, call_id: str = "", token: str = "", area: str = "") -> bool:
    pend = _PENDING.get(run_id)
    if pend is None:
        return False
    ev, holder = pend
    if holder["resolved"]:
        return False
    if area and holder["area"] and area != holder["area"]:
        return False
    if approved:
        expected_tok = str(holder["token"])
        if not call_id or call_id != str(holder["call_id"]):
            return False
        if not token or not token.isascii() or not hmac.compare_digest(token, expected_tok):
            return False
    elif (call_id and call_id != str(holder["call_id"])) or (token and (not token.isascii() or not hmac.compare_digest(token, str(holder["token"])))):
        return False
    holder["approved"] = bool(approved)
    holder["resolved"] = True
    ev.set()
    return True


def cancel(run_id: str) -> None:
    if pend := _PENDING.get(run_id):
        pend[1]["approved"] = False
        pend[1]["resolved"] = True
        pend[0].set()


def discard(run_id: str) -> None:
    _PENDING.pop(run_id, None)


async def wait(run_id: str, ev: asyncio.Event, holder: dict[str, Any]) -> bool:
    try:
        await asyncio.wait_for(ev.wait(), timeout=180.0)
    except TimeoutError:
        return False
    finally:
        _PENDING.pop(run_id, None)
    return bool(holder["approved"])
