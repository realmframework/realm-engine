import atexit
import json
import threading
import time
from pathlib import Path
from typing import Any

from core import browser_contracts as bc
from core import native_browser as nb
from core.native_browser_store import url_allowed
from features.browser_pilot import browser_network, cdp_ws, launcher, tabs_cdp

_LOCK = threading.RLock()
_SESSION: dict[str, Any] = {
    "proc": None, "browser_pid": 0, "ws_url": "", "browser_name": "", "url": "", "title": "",
    "screenshot_b64": "", "viewport_w": 960, "viewport_h": 820, "dpr": 1.0, "color_scheme": "dark",
    "seq": 1, "active_id": "bt_1", "tabs": [tabs_cdp.blank_tab(1)],
}
def is_alive() -> bool:
    return nb.is_running() if nb.is_available() else (tabs_cdp.proc_alive(_SESSION) and bool(tabs_cdp.active_tab(_SESSION)["running"] and tabs_cdp.active_tab(_SESSION)["ws_url"]))
def close_session() -> None:
    if nb.is_available():
        return nb.close()
    with _LOCK:
        cdp_ws.close_channels()
        launcher.terminate_browser(_SESSION.get("proc"))
        for tab in _SESSION["tabs"]:
            tabs_cdp.dispose_tab(_SESSION, tab, cdp_ws)
        _SESSION["seq"] = int(_SESSION["seq"]) + 1
        fresh = tabs_cdp.blank_tab(int(_SESSION["seq"]))
        _SESSION.update({"proc": None, "browser_pid": 0, "tabs": [fresh], "active_id": fresh["id"], "public_context": "", "public_relay": None})
        tabs_cdp.sync_session_from_active(_SESSION)
atexit.register(close_session)
def new_tab(*, private: bool = False) -> None:
    if nb.is_available():
        return nb.new_tab("", private=private)
    with _LOCK:
        tabs_cdp.add_blank_tab(_SESSION, private=private)
def switch_tab(tab_id: str) -> None:
    if nb.is_available():
        return nb.switch_tab(tab_id)
    with _LOCK:
        tabs_cdp.select_tab(_SESSION, tab_id)
def close_tab(tab_id: str) -> None:
    if nb.is_available():
        return nb.close_tab(tab_id)
    with _LOCK:
        tabs_cdp.remove_tab(_SESSION, tab_id, cdp_ws)
def _apply_window_and_metrics(ws_url: str) -> None:
    __import__("features.browser_pilot.stream", fromlist=["stream"]).apply_window_and_metrics(ws_url, int(_SESSION["viewport_w"]), int(_SESSION["viewport_h"]), float(_SESSION["dpr"]), str(_SESSION["color_scheme"] or "dark"))
def _ensure_tab_ws(root: Path, dev: tuple[str, int] | None) -> str:
    return tabs_cdp.ensure_tab_ws(_SESSION, root, launcher, cdp_ws, _apply_window_and_metrics, dev=dev)
def _parse_meta(res_item: dict[str, object]) -> None:
    inner = res_item.get("result")
    val = inner.get("value", "") if isinstance(inner, dict) else ""
    if isinstance(val, str) and val.startswith("{"):
        meta, tb = json.loads(val), tabs_cdp.active_tab(_SESSION)
        tb["url"], tb["title"] = str(meta.get("url") or ""), str(meta.get("title") or "")
        tabs_cdp.sync_session_from_active(_SESSION)
def _capture_state(ws_url: str) -> None:
    clip = tabs_cdp.screenshot_clip(_SESSION)
    res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": "JSON.stringify({url: location.href, title: document.title})", "returnByValue": True}), ("Page.captureScreenshot", {"format": "jpeg", "quality": 84, "clip": clip})])
    _parse_meta(res[0])
    tabs_cdp.active_tab(_SESSION)["screenshot_b64"] = str(res[1].get("data") or "")
    tabs_cdp.sync_session_from_active(_SESSION)
def snapshot() -> dict[str, object]:
    if nb.is_available():
        return nb.snapshot()
    with _LOCK:
        return tabs_cdp.cdp_snapshot(_SESSION, is_alive())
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
def run_resize(w: int, h: int, dpr: float = 1.0, scheme: str | None = None) -> None:
    if nb.is_available():
        return
    with _LOCK:
        if is_alive() and tabs_cdp.update_viewport(_SESSION, w, h, dpr, scheme):
            _apply_window_and_metrics(str(_SESSION["ws_url"]))
            time.sleep(0.1)
            _capture_state(str(_SESSION["ws_url"]))
def run_navigate(root: Path, safe_url: str, *, viewport_w: int = 0, viewport_h: int = 0, dpr: float = 0.0, color_scheme: str | None = None) -> tuple[str, str]:
    with _LOCK:
        if not url_allowed(safe_url, root):
            raise PermissionError("The current privacy policy blocks this browser destination.")
        changed, was_alive = tabs_cdp.update_viewport(_SESSION, viewport_w, viewport_h, dpr, color_scheme), is_alive()
        ws_url = _ensure_tab_ws(root, browser_network.development_destination(safe_url))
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
    with _LOCK:
        if not is_alive():
            raise ValueError("No active browser session — navigate to a URL first.")
        ws_url, cmds = str(_SESSION["ws_url"]), __import__("features.browser_pilot.stream", fromlist=["stream"]).build_interact_cmds(req, int(_SESSION["viewport_w"]), int(_SESSION["viewport_h"]))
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
        tabs_cdp.nav_history_step((ws_url := str(_SESSION["ws_url"])), action, cdp_ws)
        time.sleep(0.55)
        _capture_state(ws_url)
def eval_js(script: str) -> Any:
    if nb.is_available():
        return nb.eval_js(script)
    with _LOCK:
        if not is_alive() or not (ws_url := str(_SESSION.get("ws_url") or "")):
            return None
        res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": script, "returnByValue": True})])[0]
        return inner.get("value") if isinstance((inner := res.get("result")), dict) else None
def run_js(script: str) -> None:
    if nb.is_available():
        nb.run_js(script)
    elif is_alive() and (ws_url := str(_SESSION.get("ws_url") or "")):
        cdp_ws.cdp_send_nowait(ws_url, "Runtime.evaluate", {"expression": script})
def extract_rendered_dom() -> dict[str, str]:
    return nb.extract_rendered_dom() if nb.is_available() else __import__("features.browser_pilot.stream", fromlist=["stream"]).extract_rendered_dom()
def extract_interactive_elements() -> dict[str, object]:
    return nb.extract_interactive_elements() if nb.is_available() else __import__("features.browser_pilot.stream", fromlist=["stream"]).extract_interactive_elements()
