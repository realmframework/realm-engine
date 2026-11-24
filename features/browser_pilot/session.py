"""Isolated CDP / Native macOS WKWebView browser session lifecycle & direct input dispatch."""
from __future__ import annotations

import atexit
import json
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from core import browser_contracts as bc
from core import native_browser as nb
from features.browser_pilot import cdp_ws, launcher

_LOCK = threading.RLock()
_SESSION: dict[str, Any] = {"proc": None, "port": 0, "ws_url": "", "browser_name": "", "url": "", "title": "", "screenshot_b64": "", "viewport_w": 960, "viewport_h": 820, "dpr": 1.0, "color_scheme": "dark"}
def is_alive() -> bool:
    return nb.is_running() if nb.is_available() else (isinstance((p := _SESSION.get("proc")), subprocess.Popen) and p.poll() is None and bool(_SESSION.get("ws_url")))
def close_session() -> None:
    if nb.is_available():
        nb.close()
        return
    with _LOCK:
        cdp_ws.close_cached_sockets()
        launcher.terminate_browser(_SESSION.get("proc"))
        _SESSION.update({"proc": None, "port": 0, "ws_url": "", "url": "", "title": "", "screenshot_b64": ""})
atexit.register(close_session)
def _apply_window_and_metrics(ws_url: str) -> None:
    from features.browser_pilot import stream
    stream.apply_window_and_metrics(ws_url, int(_SESSION["viewport_w"]), int(_SESSION["viewport_h"]), float(_SESSION["dpr"]), str(_SESSION["color_scheme"] or "dark"))
def _ensure_session(root: Path) -> str:
    if is_alive():
        return str(_SESSION["ws_url"])
    close_session()
    proc, port, ws_url, bname = launcher.launch_isolated_browser(root)
    _SESSION.update({"proc": proc, "port": port, "ws_url": ws_url, "browser_name": bname})
    cdp_ws.cdp_send_batch(ws_url, [("Page.enable", {})])
    _apply_window_and_metrics(ws_url)
    return ws_url
def _parse_meta(res_item: dict[str, object]) -> None:
    inner = res_item.get("result")
    val = inner.get("value", "") if isinstance(inner, dict) else ""
    if isinstance(val, str) and val.startswith("{"):
        meta = json.loads(val)
        _SESSION["url"], _SESSION["title"] = str(meta.get("url") or ""), str(meta.get("title") or "")
def _capture_state(ws_url: str) -> None:
    res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": "JSON.stringify({url: location.href, title: document.title})", "returnByValue": True}), ("Page.captureScreenshot", {"format": "jpeg", "quality": 84})])
    _parse_meta(res[0])
    _SESSION["screenshot_b64"] = str(res[1].get("data") or "")
def snapshot() -> dict[str, object]:
    if nb.is_available():
        return nb.snapshot()
    with _LOCK:
        alive = is_alive()
        return {"running": alive, "native": False, "browser_name": str(_SESSION["browser_name"]), "viewport_w": int(_SESSION["viewport_w"]), "viewport_h": int(_SESSION["viewport_h"]), "url": str(_SESSION["url"]) if alive else "", "title": str(_SESSION["title"]) if alive else "", "screenshot_b64": str(_SESSION["screenshot_b64"]) if alive else ""}
def active_stream_target() -> tuple[str, int, int, float]:
    with _LOCK:
        return ("", 0, 0, 1.0) if (nb.is_available() or not is_alive()) else (str(_SESSION["ws_url"]), int(_SESSION["viewport_w"]), int(_SESSION["viewport_h"]), float(_SESSION["dpr"]))
def active_page_meta() -> tuple[str, str, str]:
    with _LOCK:
        return (str(_SESSION["ws_url"]), str(_SESSION["url"]), str(_SESSION["title"])) if is_alive() else ("", "", "")
def refresh_meta() -> tuple[str, str]:
    if nb.is_available():
        return nb.refresh_meta()
    with _LOCK:
        if not is_alive():
            return "", ""
        _parse_meta(cdp_ws.cdp_send_batch(str(_SESSION["ws_url"]), [("Runtime.evaluate", {"expression": "JSON.stringify({url: location.href, title: document.title})", "returnByValue": True})])[0])
        return str(_SESSION["url"]), str(_SESSION["title"])
def _update_viewport(w: int, h: int, dpr: float, scheme: str | None) -> bool:
    changed = False
    if w >= 280 and w != int(_SESSION["viewport_w"]):
        _SESSION["viewport_w"], changed = w, True
    if h >= 240 and h != int(_SESSION["viewport_h"]):
        _SESSION["viewport_h"], changed = h, True
    if dpr >= 1.0 and round(dpr, 2) != round(float(_SESSION["dpr"]), 2):
        _SESSION["dpr"], changed = min(2.0, round(dpr, 2)), True
    if scheme in {"dark", "light"} and scheme != _SESSION["color_scheme"]:
        _SESSION["color_scheme"], changed = scheme, True
    return changed
def run_resize(w: int, h: int, dpr: float = 1.0, scheme: str | None = None) -> None:
    if nb.is_available():
        return
    with _LOCK:
        if is_alive() and _update_viewport(w, h, dpr, scheme):
            ws_url = str(_SESSION["ws_url"])
            _apply_window_and_metrics(ws_url)
            time.sleep(0.1)
            _capture_state(ws_url)
def run_navigate(root: Path, safe_url: str, *, viewport_w: int = 0, viewport_h: int = 0, dpr: float = 0.0, color_scheme: str | None = None) -> tuple[str, str]:
    if nb.is_available():
        return nb.navigate(safe_url)
    with _LOCK:
        changed, was_alive = _update_viewport(viewport_w, viewport_h, dpr, color_scheme), is_alive()
        ws_url = _ensure_session(root)
        if was_alive and changed:
            _apply_window_and_metrics(ws_url)
        cdp_ws.cdp_send_batch(ws_url, [("Page.navigate", {"url": safe_url})])
        for _ in range(5):
            time.sleep(0.22)
            res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True})])[0]
            if isinstance(r := res.get("result"), dict) and r.get("value") in {"interactive", "complete"}:
                break
        _capture_state(ws_url)
        return str(_SESSION["url"] or safe_url), str(_SESSION["title"] or safe_url)
def run_interact(req: bc.BrowserInteractRequest) -> None:
    if nb.is_available():
        nb.interact(req.kind, req.x, req.y, req.text, req.key, req.delta_x, req.delta_y)
        return
    from features.browser_pilot import stream
    with _LOCK:
        if not is_alive():
            raise ValueError("No active browser session — navigate to a URL first.")
        ws_url = str(_SESSION["ws_url"])
        cmds = stream.build_interact_cmds(req, int(_SESSION["viewport_w"]), int(_SESSION["viewport_h"]))
        if req.kind == "scroll" and not req.capture and cmds:
            cdp_ws.cdp_send_nowait(ws_url, cmds[0][0], cmds[0][1])
            return
        cdp_ws.cdp_send_batch(ws_url, cmds)
        if req.capture:
            time.sleep(0.28)
            _capture_state(ws_url)
def run_nav_step(action: bc.BrowserNavAction) -> None:
    if nb.is_available():
        nb.nav_step(action)
        return
    with _LOCK:
        if not is_alive():
            raise ValueError("No active browser session.")
        ws_url = str(_SESSION["ws_url"])
        if action == "reload":
            cdp_ws.cdp_send_batch(ws_url, [("Page.reload", {"ignoreCache": False})])
        else:
            hist = cdp_ws.cdp_send_batch(ws_url, [("Page.getNavigationHistory", {})])[0]
            idx, entries = int(str(hist.get("currentIndex") or 0)), hist.get("entries") or []
            nxt = idx - 1 if action == "back" else idx + 1
            if isinstance(entries, list) and 0 <= nxt < len(entries) and isinstance(entries[nxt], dict):
                cdp_ws.cdp_send_batch(ws_url, [("Page.navigateToHistoryEntry", {"entryId": entries[nxt]["id"]})])
        time.sleep(0.55)
        _capture_state(ws_url)
def run_js(script: str) -> None:
    if nb.is_available():
        nb.run_js(script)
    elif is_alive() and (ws_url := str(_SESSION.get("ws_url") or "")):
        cdp_ws.cdp_send_nowait(ws_url, "Runtime.evaluate", {"expression": script})
def extract_rendered_dom() -> dict[str, str]:
    return nb.extract_rendered_dom() if nb.is_available() else __import__("features.browser_pilot.stream", fromlist=["stream"]).extract_rendered_dom()
def extract_interactive_elements() -> dict[str, object]:
    return nb.extract_interactive_elements() if nb.is_available() else __import__("features.browser_pilot.stream", fromlist=["stream"]).extract_interactive_elements()
