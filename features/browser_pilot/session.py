"""Isolated CDP browser session lifecycle, input dispatch, screenshot & DOM extraction."""

from __future__ import annotations

import atexit
import json
import subprocess
import threading
import time
from pathlib import Path
from typing import Any

from core import browser_contracts as bc
from features.browser_pilot import cdp_ws, launcher

_LOCK = threading.RLock()
_SESSION: dict[str, Any] = {"proc": None, "port": 0, "ws_url": "", "browser_name": "", "url": "", "title": "", "screenshot_b64": ""}
def is_alive() -> bool:
    proc: subprocess.Popen[bytes] | None = _SESSION.get("proc")
    return proc is not None and proc.poll() is None and bool(_SESSION.get("ws_url"))
def close_session() -> None:
    with _LOCK:
        launcher.terminate_browser(_SESSION.get("proc"))
        _SESSION.update({"proc": None, "port": 0, "ws_url": "", "url": "", "title": "", "screenshot_b64": ""})
atexit.register(close_session)


def _ensure_session(root: Path) -> str:
    if is_alive():
        return str(_SESSION["ws_url"])
    close_session()
    proc, port, ws_url, bname = launcher.launch_isolated_browser(root)
    _SESSION.update({"proc": proc, "port": port, "ws_url": ws_url, "browser_name": bname})
    cdp_ws.cdp_send_batch(ws_url, [
        ("Page.enable", {}),
        ("Emulation.setDeviceMetricsOverride", {"width": launcher.VIEWPORT_W, "height": launcher.VIEWPORT_H, "deviceScaleFactor": 1, "mobile": False}),
    ])
    return ws_url


def _capture_state(ws_url: str) -> None:
    res = cdp_ws.cdp_send_batch(ws_url, [
        ("Runtime.evaluate", {"expression": "JSON.stringify({url: location.href, title: document.title})", "returnByValue": True}),
        ("Page.captureScreenshot", {"format": "jpeg", "quality": 82}),
    ])
    inner = res[0].get("result")
    val = inner.get("value", "") if isinstance(inner, dict) else ""
    if isinstance(val, str) and val.startswith("{"):
        meta = json.loads(val)
        _SESSION["url"], _SESSION["title"] = str(meta.get("url") or ""), str(meta.get("title") or "")
    _SESSION["screenshot_b64"] = str(res[1].get("data") or "")


def snapshot() -> dict[str, object]:
    with _LOCK:
        alive = is_alive()
        return {
            "running": alive, "browser_name": str(_SESSION["browser_name"]),
            "url": str(_SESSION["url"]) if alive else "", "title": str(_SESSION["title"]) if alive else "",
            "screenshot_b64": str(_SESSION["screenshot_b64"]) if alive else "",
        }


def run_navigate(root: Path, safe_url: str) -> tuple[str, str]:
    with _LOCK:
        ws_url = _ensure_session(root)
        cdp_ws.cdp_send_batch(ws_url, [("Page.navigate", {"url": safe_url})])
        time.sleep(1.1)
        _capture_state(ws_url)
        return str(_SESSION["url"] or safe_url), str(_SESSION["title"] or safe_url)


def run_interact(req: bc.BrowserInteractRequest) -> None:
    with _LOCK:
        if not is_alive():
            raise ValueError("No active browser session — navigate to a URL first.")
        ws_url = str(_SESSION["ws_url"])
        if req.kind == "scroll":
            cdp_ws.cdp_send_batch(ws_url, [("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": 640, "y": 400, "deltaX": 0, "deltaY": req.delta_y})])
        elif req.kind == "click":
            cdp_ws.cdp_send_batch(ws_url, [
                ("Input.dispatchMouseEvent", {"type": "mousePressed", "x": req.x, "y": req.y, "button": "left", "clickCount": 1}),
                ("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": req.x, "y": req.y, "button": "left", "clickCount": 1}),
            ])
        elif req.kind == "type":
            cdp_ws.cdp_send_batch(ws_url, [("Input.insertText", {"text": req.text})])
        elif req.kind == "key":
            k = req.key.strip() or "Enter"
            cdp_ws.cdp_send_batch(ws_url, [("Input.dispatchKeyEvent", {"type": "keyDown", "key": k}), ("Input.dispatchKeyEvent", {"type": "keyUp", "key": k})])
        time.sleep(0.45)
        _capture_state(ws_url)


def run_nav_step(action: bc.BrowserNavAction) -> None:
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
        time.sleep(0.75)
        _capture_state(ws_url)


def extract_rendered_dom() -> dict[str, str]:
    with _LOCK:
        if not is_alive():
            raise ValueError("No active browser session — navigate to a URL first.")
        ws_url = str(_SESSION["ws_url"])
        res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": "document.documentElement.outerHTML", "returnByValue": True})])[0]
        inner = res.get("result")
        raw_html = str(inner.get("value") or "") if isinstance(inner, dict) else ""
        return {"url": str(_SESSION["url"]), "title": str(_SESSION["title"]), "raw_html": raw_html[:350_000]}


_A11Y_JS = (
    "JSON.stringify({url:location.href,title:document.title,"
    "text:(document.body&&document.body.innerText||'').replace(/\\s+/g,' ').trim().slice(0,3500),"
    "targets:Array.from(document.querySelectorAll('a,button,input,textarea,select,[role=button]'))"
    ".map(el=>{const r=el.getBoundingClientRect();return{el,r};})"
    ".filter(o=>o.r.width>4&&o.r.height>4&&o.r.top>=0&&o.r.top<1200)"
    ".slice(0,40).map((o,i)=>({index:i+1,tag:o.el.tagName.toLowerCase(),"
    "label:((o.el.innerText||o.el.getAttribute('aria-label')||o.el.getAttribute('placeholder')||o.el.getAttribute('name')||'')+'').replace(/\\s+/g,' ').trim().slice(0,120),"
    "href:(o.el.getAttribute('href')||'').slice(0,280),"
    "x:Math.round(o.r.left+o.r.width/2),y:Math.round(o.r.top+o.r.height/2)}))})"
)


def extract_interactive_elements() -> dict[str, object]:
    """Return bounded visible interactive targets & readable text for Autonomous Web Pilot."""
    with _LOCK:
        if not is_alive():
            return {"url": "", "title": "", "text": "", "targets": []}
        res = cdp_ws.cdp_send_batch(str(_SESSION["ws_url"]), [("Runtime.evaluate", {"expression": _A11Y_JS, "returnByValue": True})])[0]
        inner = res.get("result")
        val = str(inner.get("value") or "") if isinstance(inner, dict) else ""
        try:
            if val.startswith("{") and isinstance((parsed := json.loads(val)), dict):
                return parsed
        except ValueError:
            pass
        return {"url": str(_SESSION["url"]), "title": str(_SESSION["title"]), "text": "", "targets": []}
