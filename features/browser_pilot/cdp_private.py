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


def create_private_cdp_target(browser_pid: int, cdp_mod: Any, *, proxy: str = "", verify_proxy: Callable[[Callable[[str], object]], None] | None = None) -> tuple[str, str, str]:
    """Create an isolated incognito BrowserContext + blank page target; returns (ws_url, target_id, ctx_id)."""
    bws = browser_channel(browser_pid)
    if not bws:
        return "", "", ""
    params: dict[str, object] = {"disposeOnDetach": False}
    if proxy:
        params.update(proxyServer=proxy, proxyBypassList="<-loopback>")
    with suppress(Exception):
        ctx_res = cdp_mod.cdp_send_batch(bws, [("Target.createBrowserContext", params)])[0]
        ctx_id = str(ctx_res.get("browserContextId") or "")
        if not ctx_id:
            return "", "", ""
        page_args: dict[str, object] = {"url": "about:blank", "browserContextId": ctx_id}
        tgt_res = cdp_mod.cdp_send_batch(bws, [("Target.createTarget", page_args)])[0]
        tid = str(tgt_res.get("targetId") or "")
        if tid:
            if verify_proxy is not None:
                try:
                    tid = verify_tab_proxy(browser_pid, tid, page_args, verify_proxy)
                except (OSError, RuntimeError):
                    cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})])
                    return "", "", ""
            return page_channel(browser_pid, tid), tid, ctx_id
        cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})])
    return "", "", ""


def dispose_private_cdp_context(browser_pid: int, ctx_id: str, cdp_mod: Any) -> None:
    if browser_pid <= 0 or not ctx_id:
        return
    if bws := browser_channel(browser_pid):
        with suppress(Exception):
            cdp_mod.cdp_send_batch(bws, [("Target.disposeBrowserContext", {"browserContextId": ctx_id})], timeout=3.0)
