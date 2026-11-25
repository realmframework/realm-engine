"""Ephemeral CDP incognito BrowserContext target helpers for cross-platform Private Browser Tabs."""

from __future__ import annotations

import json
from contextlib import suppress
from typing import Any

from core import runtime


def _browser_ws_url(port: int) -> str:
    if port <= 0:
        return ""
    with suppress(Exception):
        with runtime.urlopen_loopback(f"http://127.0.0.1:{port}/json/version", timeout=2.0) as res:
            data = json.loads(res.read(65_536).decode("utf-8", errors="replace"))
        if isinstance(data, dict) and isinstance(data.get("webSocketDebuggerUrl"), str):
            return str(data["webSocketDebuggerUrl"])
    return ""


def create_private_cdp_target(port: int, cdp_mod: Any) -> tuple[str, str, str]:
    """Create an isolated incognito BrowserContext + blank page target; returns (ws_url, target_id, ctx_id)."""
    bws = _browser_ws_url(port)
    if not bws:
        return "", "", ""
    with suppress(Exception):
        ctx_res = cdp_mod.cdp_send_batch(bws, [("Target.createBrowserContext", {"disposeOnDetach": False})])[0]
        ctx_id = str(ctx_res.get("browserContextId") or "")
        if not ctx_id:
            return "", "", ""
        tgt_res = cdp_mod.cdp_send_batch(bws, [("Target.createTarget", {"url": "about:blank", "browserContextId": ctx_id})])[0]
        tid = str(tgt_res.get("targetId") or "")
        if tid:
            return f"ws://127.0.0.1:{port}/devtools/page/{tid}", tid, ctx_id
        cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})])
    return "", "", ""


def dispose_private_cdp_context(port: int, ctx_id: str, cdp_mod: Any) -> None:
    if port <= 0 or not ctx_id:
        return
    if bws := _browser_ws_url(port):
        with suppress(Exception):
            cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})], timeout=3.0)
