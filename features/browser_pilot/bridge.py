"""Live Built-In Browser tool execution bridge for Copilot & Main Chat agents."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from core import audit_log, autonomy_rules, browser_fx, policy
from core import browser_contracts as bc
from core.browser_tools import BrowserBridge
from features.browser_pilot import service, session


def _fx(action: str, x: int = 0, y: int = 0, label: str = "", cursor: dict[str, int] | None = None) -> None:
    try:
        fx, fy = (cursor["x"], cursor["y"]) if cursor is not None else (-1, -1)
        session.run_js(browser_fx.build_agent_overlay_js(action, x, y, label, from_x=fx, from_y=fy))
        if cursor is not None:
            if x > 0 or y > 0:
                cursor["x"], cursor["y"] = x, y
            else:
                cursor["x"] = 220 if cursor["x"] > 380 else 560
                cursor["y"] = 280 if cursor["y"] < 220 else 150
    except Exception:
        pass


def build_agent_bridge(
    get_root: Callable[[], Path],
    get_area: Callable[[], str],
    is_local_only: Callable[[], bool],
    is_module_enabled: Callable[[], bool],
) -> BrowserBridge:
    """Create guarded live Built-In Browser callbacks usable from Copilot & Main Chat without cross-slice imports."""
    cursor: dict[str, int] = {"x": 620, "y": 110}

    def _enabled() -> bool:
        root = get_root()
        return is_module_enabled() and not policy.is_module_policy_disabled("browser_pilot", root)

    def _status() -> dict[str, object]:
        snap = session.snapshot()
        return {"running": bool(snap.get("running")), "url": str(snap.get("url") or ""), "title": str(snap.get("title") or "")}

    def _navigate(url: str) -> dict[str, object]:
        root, area = get_root(), get_area()
        service.navigate(root, area, url, strict_local_only=is_local_only())
        _fx("navigate", 0, 0, f"Opened {url.replace('https://', '').replace('http://', '')[:34]}", cursor)
        audit_log.record_audit_event(root, "agent_browser_open", area=area, detail=f"Agent opened {url[:180]}")
        return service.read_agent_page()

    def _read() -> dict[str, object]:
        if is_local_only():
            raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
        if not session.is_alive():
            return {"url": "", "title": "", "text": "No page is currently open in the Built-In Browser. Call browser_open(url) first.", "targets": []}
        _fx("read", 0, 0, "Analyzing page…", cursor)
        session.refresh_meta()
        return service.read_agent_page()

    def _act(action: str, target_index: int = 0, text: str = "", key: str = "Enter", delta_y: int = 520) -> dict[str, object]:
        if is_local_only():
            raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
        if not session.is_alive():
            raise ValueError("No active browser page — call browser_open(url) first.")
        if action != "scroll":
            return {"needs_approval": True, "text": "Tell the user what action is needed and ask them to perform it in the Built-In Browser."}
        _fx("scroll", 0, 0, "Scrolling page", cursor)
        outcome = service.interact(
            get_root(), get_area(),
            bc.BrowserInteractRequest(kind="scroll", delta_y=max(-1600, min(1600, delta_y or 520)), initiator="agent", capture=False),
            strict_local_only=is_local_only(),
        )
        if outcome["needs_approval"]:
            return outcome
        time.sleep(0.25)
        session.refresh_meta()
        audit_log.record_audit_event(get_root(), "agent_browser_act", area=get_area(), detail=f"Agent {action} idx={target_index}")
        return service.read_agent_page()

    def _clip(filename: str = "") -> dict[str, object]:
        if is_local_only():
            raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
        root, area = get_root(), get_area()
        url = session.refresh_meta()[0] if session.active_page_meta()[0] else str(session.snapshot().get("url") or "")
        if not url or url == "about:blank":
            raise ValueError("No active browser page — call browser_open(url) first.")
        try:
            service.validate_browser_url(url)
        except ValueError as exc:
            raise PermissionError("The current browser page cannot be clipped by the agent.") from exc
        gate = autonomy_rules.check_action_gate(root, "tier_2")
        if gate.get("needs_approval"):
            return {"needs_approval": True, "gate": gate, "text": "Clipping this page to the vault requires your approval."}
        res = service.clip_current_page(root, area, filename)
        audit_log.record_audit_event(root, "agent_browser_clip", area=area, detail=f"Agent clipped {url[:160]} -> {res.get('path', '')}")
        return res

    return {"is_enabled": _enabled, "is_local_only": is_local_only, "status": _status, "navigate": _navigate, "read": _read, "act": _act, "clip": _clip}
