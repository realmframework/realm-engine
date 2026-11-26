"""Native browser actions dispatched on the WebKit GUI thread."""

from collections.abc import Callable
from contextlib import suppress
from threading import Event
from typing import Any


def navigate_history_step(tab: dict[str, Any], action: str, nav_event: Event, call_after: Callable[..., object]) -> None:
    nav_event.clear()

    def run() -> None:
        view = tab["wv"]
        if view is None or (action == "back" and not view.canGoBack()) or (action == "forward" and not view.canGoForward()):
            nav_event.set()
            return
        (view.goBack if action == "back" else (view.goForward if action == "forward" else view.reload))()

    call_after(run)
    nav_event.wait(timeout=2.0)


def dispose_webview(foundation: Any, wv: Any, refs: list[Any]) -> None:
    if wv is None:
        return
    with suppress(Exception):
        wv.stopLoading()
        wv.setNavigationDelegate_(None)
        wv.setUIDelegate_(None)
        wv.setHidden_(True)
        if (u := foundation.NSURL.URLWithString_("about:blank")) is not None:
            wv.loadRequest_(foundation.NSURLRequest.requestWithURL_(u))
        wv.removeFromSuperview()
    if wv in refs:
        refs.remove(wv)


def reset_tabs(state: dict[str, Any]) -> list[Any]:
    views = [tab["wv"] for tab in state["tabs"] if tab["wv"] is not None]
    seq = int(state["seq"]) + 1
    fresh = {"id": f"bt_{seq}", "wv": None, "url": "", "title": "", "running": False, "private": False}
    state.update({"seq": seq, "tabs": [fresh], "active_id": fresh["id"]})
    return views
