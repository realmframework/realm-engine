"""Live CDP SSE screencast bridge, input command builders & DOM extraction for Built-In Browser."""

from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import AsyncIterator

from fastapi import Request

from core import browser_contracts as bc
from features.browser_pilot import cdp_ws, session

_SPECIAL_KEYS: dict[str, tuple[str, int, str]] = {
    "Enter": ("Enter", 13, "\r"), "Backspace": ("Backspace", 8, ""), "Tab": ("Tab", 9, ""),
    "Escape": ("Escape", 27, ""), "Delete": ("Delete", 46, ""), "ArrowLeft": ("ArrowLeft", 37, ""),
    "ArrowUp": ("ArrowUp", 38, ""), "ArrowRight": ("ArrowRight", 39, ""), "ArrowDown": ("ArrowDown", 40, ""),
    "Home": ("Home", 36, ""), "End": ("End", 35, ""), "PageUp": ("PageUp", 33, ""), "PageDown": ("PageDown", 34, ""),
}

_A11Y_JS = (
    "JSON.stringify({url:location.href,title:document.title,"
    "text:(document.body&&document.body.innerText||'').replace(/\\s+/g,' ').trim().slice(0,3500),"
    "targets:Array.from(document.querySelectorAll('a,button,input,textarea,select,[role=button],[role=combobox],[role=searchbox],[contenteditable=true]'))"
    ".map(el=>{const r=el.getBoundingClientRect();return{el,r};})"
    ".filter(o=>o.r.width>4&&o.r.height>4&&o.r.top>=0&&o.r.top<1200)"
    ".slice(0,40).map((o,i)=>({index:i+1,tag:o.el.tagName.toLowerCase(),"
    "label:((o.el.innerText||o.el.getAttribute('aria-label')||o.el.getAttribute('placeholder')||o.el.getAttribute('name')||'')+'').replace(/\\s+/g,' ').trim().slice(0,120),"
    "href:(o.el.getAttribute('href')||'').slice(0,280),"
    "x:Math.round(o.r.left+o.r.width/2),y:Math.round(o.r.top+o.r.height/2)}))})"
)


def apply_window_and_metrics(ws_url: str, w: int, h: int, dpr: float, scheme: str) -> None:
    """Match both the companion content bounds and CSS viewport to the split pane."""
    try:
        window = cdp_ws.cdp_send_batch(ws_url, [("Browser.getWindowForTarget", {})])[0]
        wid = window.get("windowId")
        if wid is not None:
            cdp_ws.cdp_send_batch(ws_url, [("Browser.setWindowBounds", {"windowId": wid, "bounds": {"width": w, "height": h}})])
    except Exception:
        pass
    cdp_ws.cdp_send_batch(ws_url, [("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": dpr, "mobile": False}), ("Emulation.setEmulatedMedia", {"features": [{"name": "prefers-color-scheme", "value": scheme}]})])


def build_interact_cmds(req: bc.BrowserInteractRequest, vw: int, vh: int) -> list[tuple[str, dict[str, object]]]:
    """Translate a BrowserInteractRequest into low-latency CDP input events."""
    if req.kind == "scroll":
        sx, sy = (req.x if 0 < req.x < vw else vw // 2), (req.y if 0 < req.y < vh else vh // 2)
        return [("Input.dispatchMouseEvent", {"type": "mouseWheel", "x": sx, "y": sy, "deltaX": req.delta_x, "deltaY": req.delta_y})]
    if req.kind in {"click", "dblclick"}:
        cnt = 2 if req.kind == "dblclick" else 1
        return [
            ("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": req.x, "y": req.y}),
            ("Input.dispatchMouseEvent", {"type": "mousePressed", "x": req.x, "y": req.y, "button": "left", "clickCount": cnt}),
            ("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": req.x, "y": req.y, "button": "left", "clickCount": cnt}),
        ]
    if req.kind == "type":
        return [("Input.insertText", {"text": req.text})]
    k = req.key.strip() or "Enter"
    code, vk, txt = _SPECIAL_KEYS.get(k, (k, 0, k if len(k) == 1 else ""))
    dn: dict[str, object] = {"type": "keyDown", "key": k, "code": code, **({"windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk} if vk else {}), **({"text": txt, "unmodifiedText": txt} if txt else {})}
    up: dict[str, object] = {"type": "keyUp", "key": k, "code": code, **({"windowsVirtualKeyCode": vk, "nativeVirtualKeyCode": vk} if vk else {})}
    return [("Input.dispatchKeyEvent", dn), ("Input.dispatchKeyEvent", up)]


def extract_rendered_dom() -> dict[str, str]:
    ws_url, url, title = session.active_page_meta()
    if not ws_url:
        raise ValueError("No active browser session — navigate to a URL first.")
    live_url, live_title = session.refresh_meta()
    res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": "document.documentElement.outerHTML", "returnByValue": True})])[0]
    raw_html = str(inner.get("value") or "") if isinstance((inner := res.get("result")), dict) else ""
    return {"url": live_url or url, "title": live_title or title, "raw_html": raw_html[:350_000]}


def extract_interactive_elements() -> dict[str, object]:
    ws_url, url, title = session.active_page_meta()
    if not ws_url:
        return {"url": "", "title": "", "text": "", "targets": []}
    live_url, live_title = session.refresh_meta()
    auth_url, auth_title = live_url or url, live_title or title
    res = cdp_ws.cdp_send_batch(ws_url, [("Runtime.evaluate", {"expression": _A11Y_JS, "returnByValue": True})])[0]
    val = str(inner.get("value") or "") if isinstance((inner := res.get("result")), dict) else ""
    try:
        if val.startswith("{") and isinstance((parsed := json.loads(val)), dict):
            text = str(parsed.get("text") or "")[:3500]
            raw_targets = parsed.get("targets")
            targets = raw_targets[:40] if isinstance(raw_targets, list) else []
            return {"url": auth_url, "title": auth_title, "text": text, "targets": targets}
    except ValueError:
        pass
    return {"url": auth_url, "title": auth_title, "text": "", "targets": []}


async def sse_screencast(request: Request) -> AsyncIterator[str]:
    """Stream live CDP screencast JPEG frames & navigation metadata over SSE with 0-frame backlog."""
    ws_url, _, _, _ = session.active_stream_target()
    if not ws_url:
        yield f"data: {json.dumps({'type': 'idle'})}\n\n"
        return
    yield ": connected\n\n"
    loop, stop = asyncio.get_running_loop(), threading.Event()
    queue: asyncio.Queue[dict[str, object] | None] = asyncio.Queue(maxsize=1)

    def _enqueue(item: dict[str, object] | None) -> None:
        if queue.full() and item is not None:
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(item)
        except asyncio.QueueFull:
            pass

    def _worker() -> None:
        try:
            for ev in cdp_ws.cdp_screencast_iter(ws_url, 1920, 1440, stop):
                if stop.is_set():
                    break
                if ev.get("type") == "meta_dirty":
                    u, ttl = session.refresh_meta()
                    meta_ev: dict[str, object] = {"type": "meta", "url": u, "title": ttl}
                    loop.call_soon_threadsafe(_enqueue, meta_ev)
                else:
                    loop.call_soon_threadsafe(_enqueue, ev)
        except Exception:
            pass
        finally:
            loop.call_soon_threadsafe(_enqueue, None)

    threading.Thread(target=_worker, name="realm-cdp-stream", daemon=True).start()
    try:
        while not await request.is_disconnected():
            try:
                item = await asyncio.wait_for(queue.get(), timeout=1.0)
            except TimeoutError:
                if not session.is_alive():
                    break
                continue
            if item is None:
                break
            yield f"data: {json.dumps(item)}\n\n"
    finally:
        stop.set()
