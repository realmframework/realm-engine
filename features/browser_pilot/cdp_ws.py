"""CDP commands and screencast over the browser process's private control channel."""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable, Iterator
from contextlib import suppress
from typing import Any
from urllib.parse import urlsplit

from features.browser_pilot import cdp_channel

_CHANNELS: dict[int, dict[str, Any]] = {}


def register(pid: int, reader: cdp_channel.ControlStream, writer: cdp_channel.ControlStream) -> str:
    _CHANNELS[pid] = cdp_channel.open_channel(reader, writer)
    return browser_channel(pid)


def browser_channel(pid: int) -> str:
    state = _CHANNELS.get(pid)
    return f"pipe://{pid}/browser" if state is not None and not state["closed"].is_set() else ""


def page_channel(pid: int, target: str) -> str:
    return f"pipe://{pid}/page/{target}" if browser_channel(pid) else ""


def unregister(pid: int) -> None:
    if (state := _CHANNELS.pop(pid, None)) is not None:
        with suppress(OSError):
            state["writer"].close()


def close_channels() -> None:
    for pid in tuple(_CHANNELS):
        unregister(pid)


def _channel(address: str) -> tuple[dict[str, Any], str]:
    url = urlsplit(address)
    if url.scheme != "pipe" or not url.netloc.isdecimal():
        raise ValueError("Browser control requires the private process pipe.")
    state = _CHANNELS.get(int(url.netloc))
    if state is None:
        raise ConnectionError("The browser control channel is closed.")
    if url.path == "/browser":
        return state, ""
    target = url.path.removeprefix("/page/")
    with state["attach_lock"]:
        if target not in state["targets"]:
            response = cdp_channel.send(state, "Target.attachToTarget", {"targetId": target, "flatten": True})
            state["targets"][target] = str(response["sessionId"])
        session_id = str(state["targets"][target])
    return state, session_id


def forget_target(pid: int, target: str) -> None:
    if (state := _CHANNELS.get(pid)) is not None:
        with state["attach_lock"]:
            state["targets"].pop(target, None)


def cdp_send_batch(address: str, commands: list[tuple[str, dict[str, object]]], timeout: float = 12.0) -> list[dict[str, object]]:
    state, sid = _channel(address)
    return [cdp_channel.send(state, method, params, sid, timeout=timeout) for method, params in commands]


def cdp_send_nowait(address: str, method: str, params: dict[str, object], timeout: float = 6.0) -> None:
    state, sid = _channel(address)
    cdp_channel.send(state, method, params, sid, timeout=None)


def cdp_screencast_iter(address: str, max_w: int, max_h: int, stop_event: threading.Event) -> Iterator[dict[str, object]]:
    state, sid = _channel(address)
    events: queue.Queue[dict[str, Any]] = queue.Queue(16)
    with state["lock"]:
        if sid in state["events"]:
            return
        state["events"][sid] = events
    try:
        cfg = {"format": "jpeg", "quality": 70, "maxWidth": max(320, min(1920, max_w)), "maxHeight": max(240, min(1440, max_h)), "everyNthFrame": 1}
        cdp_channel.send(state, "Page.startScreencast", cfg, sid)
        while not (stop_event.is_set() or state["closed"].is_set()):
            try:
                msg = events.get(timeout=0.45)
            except queue.Empty:
                continue
            method = msg.get("method")
            if method == "Page.screencastFrame" and isinstance(params := msg.get("params"), dict):
                meta = raw_meta if isinstance((raw_meta := params.get("metadata")), dict) else {}
                yield {"type": "frame", "data": str(params.get("data") or ""), "w": meta.get("deviceWidth"), "h": meta.get("deviceHeight")}
            elif method in {"Page.frameNavigated", "Page.navigatedWithinDocument", "Page.loadEventFired"}:
                yield {"type": "meta_dirty"}
    finally:
        with suppress(OSError, RuntimeError):
            cdp_channel.send(state, "Page.stopScreencast", {}, sid, timeout=None)
        with state["lock"]:
            state["events"].pop(sid, None)


def verify_tab_proxy(pid: int, probe_id: str, create_params: dict[str, object], verify: Callable[[Callable[[str], object]], None]) -> str:
    """Probe in a disposable target so proxy checks never enter user tab history."""
    probe, browser = page_channel(pid, probe_id), browser_channel(pid)
    try:
        verify(lambda url: cdp_send_batch(probe, [("Page.navigate", {"url": url})], timeout=8.0))
        result = cdp_send_batch(browser, [("Target.createTarget", create_params)])[0].get("targetId")
    finally:
        with suppress(OSError, RuntimeError):
            cdp_send_batch(browser, [("Target.closeTarget", {"targetId": probe_id})], timeout=2.0)
        forget_target(pid, probe_id)
    if not isinstance(result, str) or not result:
        raise RuntimeError("Could not open a protected browser tab.")
    return result


def create_context_tab(pid: int, context: str) -> tuple[str, str]:
    """Open a blank page in an existing, verified browsing context."""
    if context and (channel := browser_channel(pid)):
        target = cdp_send_batch(channel, [("Target.createTarget", {"url": "about:blank", "browserContextId": context})])[0].get("targetId")
        if isinstance(target, str) and target:
            return page_channel(pid, target), target
    return "", ""
