"""Persistent isolated WKWebsiteDataStore, WebView factory & frame/delegate helpers for macOS browser."""
from __future__ import annotations

import json
import uuid
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

from core import policy
from core.net_security import is_safe_loopback_url, resolve_pinned_url

UA_SAFARI = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"
_PORTS = frozenset({80, 443, 8080, 8443})


def is_local_only(data_dir: Path) -> bool:
    admin = policy.load_admin_policy(data_dir)
    if admin.active and admin.enforce_local_only:
        return True
    p = data_dir / "workspace.json"
    try:
        raw = json.loads(p.read_text(encoding="utf-8")) if p.is_file() and not p.is_symlink() else {}
        return bool(raw.get("strict_local_only", True)) if isinstance(raw, dict) else True
    except (OSError, ValueError):
        return True


def url_allowed(url_str: str, data_dir: Path) -> bool:
    if not url_str or url_str == "about:blank" or is_safe_loopback_url(url_str):
        return True
    if is_local_only(data_dir):
        return False
    try:
        resolve_pinned_url(url_str, allow_private=False, allowed_ports=_PORTS, resolve_dns=False)
        return True
    except Exception:
        return False


def req_url(action: Any) -> str:
    return str(action.request().URL().absoluteString() or "") if action.request() and action.request().URL() else ""


def ephemeral_data_store(webkit: Any) -> Any:
    """Return a fresh non-persistent WKWebsiteDataStore (isolated cookies/storage, cleared on close)."""
    return webkit.WKWebsiteDataStore.nonPersistentDataStore()


def persistent_data_store(webkit: Any, foundation: Any, data_dir: Path) -> Any:
    """Return a dedicated persistent WKWebsiteDataStore isolated from Safari (persists cookies across restarts)."""
    if hasattr(webkit.WKWebsiteDataStore, "dataStoreForIdentifier_"):
        with suppress(Exception):
            store_uuid = uuid.uuid5(uuid.NAMESPACE_URL, f"realm-engine-browser:{data_dir.resolve()}")
            ns_uuid = foundation.NSUUID.alloc().initWithUUIDString_(str(store_uuid))
            if ns_uuid is not None:
                return webkit.WKWebsiteDataStore.dataStoreForIdentifier_(ns_uuid)
    return webkit.WKWebsiteDataStore.defaultDataStore()


def create_child_webview(appkit: Any, webkit: Any, parent: Any, data_store: Any, delegate: Any) -> Any:
    cfg = webkit.WKWebViewConfiguration.alloc().init()
    cfg.setWebsiteDataStore_(data_store)
    wv = webkit.WKWebView.alloc().initWithFrame_configuration_(appkit.NSMakeRect(0, 0, 800, 760), cfg)
    wv.setCustomUserAgent_(UA_SAFARI)
    wv.setNavigationDelegate_(delegate)
    wv.setUIDelegate_(delegate)
    wv.setHidden_(True)
    parent.addSubview_positioned_relativeTo_(wv, appkit.NSWindowAbove, None)
    return wv


def dispose_webview(foundation: Any, wv: Any) -> None:
    if wv is None:
        return
    with suppress(Exception):
        wv.setHidden_(True)
        if (u := foundation.NSURL.URLWithString_("about:blank")) is not None:
            wv.loadRequest_(foundation.NSURLRequest.requestWithURL_(u))
        wv.removeFromSuperview()


def apply_tab_frames(appkit: Any, st: dict[str, Any], act: dict[str, Any], ensure_wv: Callable[[dict[str, Any]], Any]) -> None:
    x, y, w, h = float(st["x"]), float(st["y"]), max(1.0, float(st["w"])), max(1.0, float(st["h"]))
    app_name = appkit.NSAppearanceNameAqua if st["scheme"] == "light" else appkit.NSAppearanceNameDarkAqua
    for tb in list(st["tabs"]):
        wv = tb["wv"] or (ensure_wv(tb) if (tb is act and tb["running"]) else None)
        if wv is None or (parent := wv.superview()) is None:
            continue
        if tb is act and st["visible"] and tb["running"] and w >= 120 and h >= 120:
            fy = y if bool(parent.isFlipped()) else max(0.0, float(parent.bounds().size.height) - y - h)
            wv.setFrame_(appkit.NSMakeRect(x, fy, w, h))
            with suppress(Exception):
                wv.setAppearance_(appkit.NSAppearance.appearanceNamed_(app_name))
            wv.setHidden_(False)
        else:
            wv.setHidden_(True)


def build_native_snapshot(st: dict[str, Any], act: dict[str, Any]) -> dict[str, object]:
    return {
        "running": bool(act["running"]), "native": True, "browser_name": "WebKit Native",
        "private": bool(act.get("private", False)),
        "viewport_w": int(st["w"]), "viewport_h": int(st["h"]),
        "url": str(act["url"]) if act["running"] else "", "title": str(act["title"]) if act["running"] else "",
        "screenshot_b64": "", "active_tab_id": str(act["id"]),
        "tabs": [{"id": str(tb["id"]), "url": str(tb["url"]), "title": str(tb["title"]), "running": bool(tb["running"]), "private": bool(tb.get("private", False))} for tb in st["tabs"]],
    }


def build_meta_sync_js(st: dict[str, Any], act: dict[str, Any], tb: dict[str, Any]) -> str:
    """Build JS push syncing active tab, full tab list & URL/title back to the host UI immediately."""
    snap = build_native_snapshot(st, act)
    return (
        "window.realmNativeBrowserMeta && window.realmNativeBrowserMeta("
        f"{json.dumps(str(tb['url']))}, {json.dumps(str(tb['title']))}, {json.dumps(str(tb['id']))}, "
        f"{json.dumps(snap['tabs'])}, {json.dumps(str(snap['active_tab_id']))}, {json.dumps(bool(snap['private']))});"
    )


def make_wk_delegate(
    foundation: Any,
    webkit: Any,
    data_dir: Path,
    on_meta: Callable[[Any], None],
    on_done: Callable[[], None],
    on_popup: Callable[[str, Any], None],
) -> Any:
    class _Delegate(foundation.NSObject):
        def webView_decidePolicyForNavigationAction_decisionHandler_(self, _wv: Any, action: Any, handler: Any) -> None:
            tf = action.targetFrame()
            u = req_url(action)
            ok = url_allowed(u, data_dir) if (tf is None or bool(tf.isMainFrame())) else (not is_local_only(data_dir) or is_safe_loopback_url(u))
            handler(webkit.WKNavigationActionPolicyAllow if ok else webkit.WKNavigationActionPolicyCancel)
        def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(self, wv: Any, _cfg: Any, action: Any, _feat: Any) -> None:
            if (u := req_url(action)) and url_allowed(u, data_dir):
                on_popup(u, wv)
            return None
        def webView_didCommitNavigation_(self, wv: Any, _nav: Any) -> None:
            on_meta(wv)
        def webView_didFinishNavigation_(self, wv: Any, _nav: Any) -> None:
            on_meta(wv)
            on_done()
        def webView_didFailProvisionalNavigation_withError_(self, _wv: Any, _nav: Any, _err: Any) -> None:
            on_done()
        def webView_didFailNavigation_withError_(self, _wv: Any, _nav: Any, _err: Any) -> None:
            on_done()
    return _Delegate.alloc().init()
