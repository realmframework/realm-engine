"""Multi-tab state, CDP target management & plain-text clip fallback for Built-In Browser."""
from __future__ import annotations

import json
import subprocess
from contextlib import suppress
from datetime import UTC, datetime
from typing import Any

from features.browser_pilot import browser_proxy, cdp_private, cdp_ws


def blank_tab(seq: int, *, private: bool = False) -> dict[str, Any]:
    return {"id": f"bt_{seq}", "ws_url": "", "target_id": "", "ctx_id": "", "url": "", "title": "", "running": False, "private": bool(private), "screenshot_b64": ""}
def proc_alive(sess: dict[str, Any]) -> bool:
    return isinstance((p := sess.get("proc")), subprocess.Popen) and p.poll() is None and bool(cdp_ws.browser_channel(p.pid))
def active_tab(sess: dict[str, Any]) -> dict[str, Any]:
    tabs: list[dict[str, Any]] = sess["tabs"]
    if not tabs:
        sess["seq"] = int(sess["seq"]) + 1
        tabs.append(blank_tab(int(sess["seq"])))
    return next((tb for tb in tabs if tb["id"] == sess["active_id"]), tabs[0])
def sync_session_from_active(sess: dict[str, Any]) -> dict[str, Any]:
    tb = active_tab(sess)
    sess["active_id"] = tb["id"]
    sess.update({"ws_url": tb["ws_url"], "url": tb["url"], "title": tb["title"], "screenshot_b64": tb["screenshot_b64"]})
    return tb

def close_cdp_target(browser_pid: int, target_id: str) -> None:
    if channel := cdp_ws.browser_channel(browser_pid):
        with suppress(OSError, RuntimeError):
            cdp_ws.cdp_send_batch(channel, [("Target.closeTarget", {"targetId": target_id})], timeout=2.0)
        cdp_ws.forget_target(browser_pid, target_id)
def add_blank_tab(sess: dict[str, Any], *, private: bool = False) -> None:
    sess["seq"] = int(sess["seq"]) + 1
    tb = blank_tab(int(sess["seq"]), private=private)
    sess["tabs"].append(tb)
    sess["active_id"] = tb["id"]
    sync_session_from_active(sess)
def select_tab(sess: dict[str, Any], tab_id: str) -> None:
    if any(tb["id"] == tab_id for tb in sess["tabs"]):
        sess["active_id"] = tab_id
        sync_session_from_active(sess)
def remove_tab(sess: dict[str, Any], tab_id: str, cdp_mod: Any = None) -> None:
    tabs: list[dict[str, Any]] = sess["tabs"]
    if (idx := next((i for i, tb in enumerate(tabs) if tb["id"] == tab_id), -1)) < 0:
        return
    removed = tabs.pop(idx)
    dispose_tab(sess, removed, cdp_mod)
    if not tabs:
        sess["seq"] = int(sess["seq"]) + 1
        tabs.append(blank_tab(int(sess["seq"])))
    if sess["active_id"] == tab_id:
        sess["active_id"] = tabs[min(idx, len(tabs) - 1)]["id"]
    sync_session_from_active(sess)
def public_tabs(tabs: list[dict[str, Any]]) -> list[dict[str, object]]:
    return [{"id": str(tb["id"]), "url": str(tb["url"]), "title": str(tb["title"]), "running": bool(tb["running"]), "private": bool(tb.get("private", False))} for tb in tabs]
def update_viewport(sess: dict[str, Any], w: int, h: int, dpr: float, scheme: str | None) -> bool:
    changed = False
    for key, val, ok in (("viewport_w", w, w >= 280), ("viewport_h", h, h >= 240), ("dpr", min(2.0, round(dpr, 2)), dpr >= 1.0), ("color_scheme", scheme, scheme in {"dark", "light"})):
        if ok and val != sess[key]:
            sess[key], changed = val, True
    return changed

def cdp_snapshot(sess: dict[str, Any], alive: bool) -> dict[str, object]:
    tb = active_tab(sess)
    return {
        "running": alive, "native": False, "browser_name": str(sess["browser_name"]), "private": bool(tb.get("private", False)),
        "viewport_w": int(sess["viewport_w"]), "viewport_h": int(sess["viewport_h"]),
        "url": str(tb["url"]) if alive else "", "title": str(tb["title"]) if alive else "",
        "screenshot_b64": str(tb["screenshot_b64"]) if alive else "",
        "active_tab_id": str(tb["id"]), "tabs": public_tabs(sess["tabs"]),
    }

def dispose_tab(sess: dict[str, Any], tab: dict[str, Any], cdp_mod: Any) -> None:
    if proc_alive(sess):
        browser_pid = int(sess["browser_pid"])
        if tab.get("target_id"):
            close_cdp_target(browser_pid, str(tab["target_id"]))
        if tab.get("ctx_id") and cdp_mod is not None:
            cdp_private.dispose_private_cdp_context(browser_pid, str(tab["ctx_id"]), cdp_mod)
    if (close_proxy := tab.pop("close_proxy", None)) is not None:
        close_proxy()
    tab.update({"ws_url": "", "target_id": "", "ctx_id": "", "running": False, "screenshot_b64": ""})


def ensure_tab_ws(sess: dict[str, Any], root: Any, launcher_mod: Any, cdp_mod: Any, apply_metrics: Any, *, dev: tuple[str, int] | None = None) -> str:
    tb = active_tab(sess)
    if tb.get("development") != dev:
        dispose_tab(sess, tb, cdp_mod)
        tb["development"] = dev
    if proc_alive(sess) and tb["ws_url"]:
        return str(tb["ws_url"])
    if not proc_alive(sess):
        if (old_process := sess.get("proc")) is not None:
            launcher_mod.terminate_browser(old_process)
            for tab in sess["tabs"]:
                dispose_tab(sess, tab, cdp_mod)
        proc, bname, ws_url, context, relay = launcher_mod.launch_isolated_browser(root)
        sess.update({"proc": proc, "browser_pid": proc.pid, "browser_name": bname, "public_context": context, "public_relay": relay})
        if not tb.get("private") and dev is None:
            tb.update({"ws_url": ws_url, "target_id": ws_url.rsplit("/", 1)[-1], "running": True})
            cdp_mod.cdp_send_batch(ws_url, [("Page.enable", {})])
            apply_metrics(ws_url)
            sync_session_from_active(sess)
            return ws_url
        close_cdp_target(proc.pid, ws_url.rsplit("/", 1)[-1])
    browser_pid = int(sess["browser_pid"])
    proxy, _, verify_proxy = sess["public_relay"]
    if dev is not None:
        if sum(bool(tab.get("close_proxy")) for tab in sess["tabs"]) >= 12:
            raise ValueError("Close a development preview before opening another.")
        proxy, tb["close_proxy"], verify_proxy = browser_proxy.start_proxy(lambda: True, dev)
    if tb.get("private") or dev is not None:
        ws_url, tid, ctx_id = cdp_private.create_protected_cdp_target(browser_pid, cdp_mod, proxy=proxy, verify_proxy=verify_proxy)
    else:
        ws_url, tid, ctx_id = *cdp_ws.create_context_tab(browser_pid, str(sess["public_context"])), ""
    if not ws_url:
        dispose_tab(sess, tb, cdp_mod)
        raise RuntimeError("Could not open browser tab target.")
    tb.update({"ws_url": ws_url, "target_id": tid, "ctx_id": ctx_id, "running": True})
    cdp_mod.cdp_send_batch(ws_url, [("Page.enable", {})])
    apply_metrics(ws_url)
    sync_session_from_active(sess)
    return ws_url

def nav_history_step(ws_url: str, action: str, cdp_mod: Any) -> None:
    if action == "reload":
        cdp_mod.cdp_send_batch(ws_url, [("Page.reload", {"ignoreCache": False})])
        return
    hist = cdp_mod.cdp_send_batch(ws_url, [("Page.getNavigationHistory", {})])[0]
    idx, entries = int(str(hist.get("currentIndex") or 0)), hist.get("entries") or []
    if isinstance(entries, list) and 0 <= (nxt := idx - 1 if action == "back" else idx + 1) < len(entries) and isinstance(entries[nxt], dict):
        cdp_mod.cdp_send_batch(ws_url, [("Page.navigateToHistoryEntry", {"entryId": entries[nxt]["id"]})])

def fallback_clip_markdown(title_hint: str, source_url: str, body_text: str) -> tuple[str, str]:
    clean = body_text.strip()
    if not clean:
        raise ValueError("No readable article text could be extracted from this page")
    safe_url = " ".join(source_url.replace("\x00", "").split())[:500]
    title = " ".join((title_hint or safe_url).replace("\x00", "").split())[:140] or "Web Clip"
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    return title, f"---\ntitle: {json.dumps(title)}\nsource_url: {json.dumps(safe_url)}\nclipped_at: {day}\ntags: [web-clip]\n---\n\n# {title}\n\n> Source: {safe_url}\n\n{clean}\n"

def screenshot_clip(sess: dict[str, Any]) -> dict[str, object]:
    width, height, dpr = int(sess["viewport_w"]), int(sess["viewport_h"]), float(sess["dpr"])
    return {"x": 0, "y": 0, "width": width, "height": height, "scale": min(1.0, 1920 / (width * dpr), 1440 / (height * dpr))}
