"""Live Built-In Browser tool execution bridge for Copilot & Main Chat agents."""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path

from core import audit_log, browser_fx, policy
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
        return session.extract_interactive_elements()

    def _read() -> dict[str, object]:
        if is_local_only():
            raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
        if not session.is_alive():
            return {"url": "", "title": "", "text": "No page is currently open in the Built-In Browser. Call browser_open(url) first.", "targets": []}
        _fx("read", 0, 0, "Analyzing page…", cursor)
        session.refresh_meta()
        return session.extract_interactive_elements()

    def _act(action: str, target_index: int = 0, text: str = "", key: str = "Enter", delta_y: int = 520) -> dict[str, object]:
        if is_local_only():
            raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
        if not session.is_alive():
            raise ValueError("No active browser page — call browser_open(url) first.")
        x, y, tlabel = 0, 0, ""
        if target_index > 0:
            snap = session.extract_interactive_elements()
            raw_t = snap.get("targets")
            targets = [t for t in raw_t if isinstance(t, dict)] if isinstance(raw_t, list) else []
            if (tgt := next((t for t in targets if int(str(t.get("index") or 0)) == target_index), None)) is not None:
                x, y, tlabel = int(str(tgt.get("x") or 0)), int(str(tgt.get("y") or 0)), str(tgt.get("label") or "")[:24]
        if action == "fill_and_submit":
            if x > 0 or y > 0:
                _fx("fill_and_submit", x, y, f"Clicking {tlabel}" if tlabel else "Focusing input", cursor)
                time.sleep(0.62)
                session.run_interact(bc.BrowserInteractRequest(kind="click", x=x, y=y, initiator="user", capture=False))
                time.sleep(0.16)
            if text:
                _fx("type", x, y, f"Typing “{text[:24]}”", cursor)
                time.sleep(0.28)
                session.run_interact(bc.BrowserInteractRequest(kind="type", text=text[:1000], initiator="user", capture=False))
                time.sleep(0.14)
            session.run_interact(bc.BrowserInteractRequest(kind="key", key="Enter", initiator="user", capture=False))
            time.sleep(1.1)
            _fx("read", 0, 0, "Reading results…", cursor)
        elif action == "click":
            _fx("click", x, y, f"Clicking {tlabel}" if tlabel else "Clicking", cursor)
            time.sleep(0.62)
            session.run_interact(bc.BrowserInteractRequest(kind="click", x=x, y=y, initiator="user", capture=False))
            time.sleep(0.65)
        elif action == "type":
            if x > 0 or y > 0:
                _fx("click", x, y, f"Focusing {tlabel}" if tlabel else "Focusing input", cursor)
                time.sleep(0.55)
                session.run_interact(bc.BrowserInteractRequest(kind="click", x=x, y=y, initiator="user", capture=False))
                time.sleep(0.12)
            _fx("type", x, y, f"Typing “{text[:24]}”", cursor)
            session.run_interact(bc.BrowserInteractRequest(kind="type", text=text[:1000], initiator="user", capture=False))
            time.sleep(0.2)
        elif action == "key":
            _fx("type", x, y, f"Pressing {key or 'Enter'}", cursor)
            session.run_interact(bc.BrowserInteractRequest(kind="key", key=key or "Enter", initiator="user", capture=False))
            time.sleep(0.75)
        else:
            _fx("scroll", 0, 0, "Scrolling page", cursor)
            session.run_interact(bc.BrowserInteractRequest(kind="scroll", delta_y=max(-1600, min(1600, delta_y or 520)), initiator="user", capture=False))
            time.sleep(0.25)
        session.refresh_meta()
        audit_log.record_audit_event(get_root(), "agent_browser_act", area=get_area(), detail=f"Agent {action} idx={target_index}")
        return session.extract_interactive_elements()

    def _clip(filename: str = "") -> dict[str, object]:
        if is_local_only():
            raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
        return service.clip_current_page(get_root(), get_area(), filename)

    return {"is_enabled": _enabled, "is_local_only": is_local_only, "status": _status, "navigate": _navigate, "read": _read, "act": _act, "clip": _clip}
