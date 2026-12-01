"""Ephemeral CDP incognito BrowserContext target helpers for cross-platform Private Browser Tabs."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import suppress
from typing import Any

from features.browser_pilot.cdp_ws import (
    browser_channel,
    page_channel,
    verify_tab_proxy,
)


def create_protected_cdp_target(browser_pid: int, cdp_mod: Any, *, proxy: str, verify_proxy: Callable[[Callable[[str], object]], None]) -> tuple[str, str, str]:
    """Create and verify a BrowserContext with a fixed proxy before loading user pages."""
    bws = browser_channel(browser_pid)
    if not bws or not proxy:
        return "", "", ""
    params: dict[str, object] = {"disposeOnDetach": True, "proxyServer": proxy, "proxyBypassList": "<-loopback>"}
    ctx_id = ""
    try:
        ctx_res = cdp_mod.cdp_send_batch(bws, [("Target.createBrowserContext", params)])[0]
        ctx_id = str(ctx_res.get("browserContextId") or "")
        if not ctx_id:
            return "", "", ""
        page_args: dict[str, object] = {"url": "about:blank", "browserContextId": ctx_id}
        tgt_res = cdp_mod.cdp_send_batch(bws, [("Target.createTarget", page_args)])[0]
        tid = str(tgt_res.get("targetId") or "")
        if tid:
            tid = verify_tab_proxy(browser_pid, tid, page_args, verify_proxy)
            return page_channel(browser_pid, tid), tid, ctx_id
    except (OSError, RuntimeError, ValueError, KeyError, IndexError):
        pass
    dispose_private_cdp_context(browser_pid, ctx_id, cdp_mod)
    return "", "", ""


def dispose_private_cdp_context(browser_pid: int, ctx_id: str, cdp_mod: Any) -> None:
    if browser_pid <= 0 or not ctx_id:
        return
    if bws := browser_channel(browser_pid):
        with suppress(Exception):
            cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})], timeout=3.0)
