"""Ephemeral CDP incognito BrowserContext target helpers for cross-platform Private Browser Tabs."""

from __future__ import annotations

from contextlib import suppress
from typing import Any

from features.browser_pilot.cdp_ws import browser_channel, page_channel


def create_private_cdp_target(browser_pid: int, cdp_mod: Any) -> tuple[str, str, str]:
    """Create an isolated incognito BrowserContext + blank page target; returns (ws_url, target_id, ctx_id)."""
    bws = browser_channel(browser_pid)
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
            return page_channel(browser_pid, tid), tid, ctx_id
        cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})])
    return "", "", ""


def dispose_private_cdp_context(browser_pid: int, ctx_id: str, cdp_mod: Any) -> None:
    if browser_pid <= 0 or not ctx_id:
        return
    if bws := browser_channel(browser_pid):
        with suppress(Exception):
            cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})], timeout=3.0)
