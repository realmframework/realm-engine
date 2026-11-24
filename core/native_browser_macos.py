"""Native 120Hz macOS WKWebView child subview embedded directly inside pywebview's NSWindow."""
from __future__ import annotations

import importlib
import json
import sys
import threading
from contextlib import suppress
from pathlib import Path
from typing import Any

from core import native_browser
from core.net_security import resolve_pinned_url

_UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Safari/605.1.15"
_PORTS, _REFS = frozenset({80, 443, 8080, 8443}), []  # type: ignore[var-annotated]
def _is_local_only(data_dir: Path) -> bool:
    p = data_dir / "workspace.json"
    try:
        raw = json.loads(p.read_text(encoding="utf-8")) if p.is_file() and not p.is_symlink() else {}
        return bool(raw.get("strict_local_only", True)) if isinstance(raw, dict) else True
    except (OSError, ValueError):
        return True
def _url_allowed(url_str: str, data_dir: Path) -> bool:
    if not url_str or url_str == "about:blank":
        return True
    if _is_local_only(data_dir):
        return False
    try:
        resolve_pinned_url(url_str, allow_private=False, allowed_ports=_PORTS, resolve_dns=False)
        return True
    except Exception:
        return False
def _req_url(action: Any) -> str:
    return str(action.request().URL().absoluteString() or "") if action.request() and action.request().URL() else ""
def attach_native_browser(win: Any, data_dir: Path) -> bool:
    """Attach an isolated nonPersistent child WKWebView inside the macOS pywebview window."""
    if sys.platform != "darwin":
        return False
    try:
        appkit, foundation, webkit, app_helper = (importlib.import_module(m) for m in ("AppKit", "Foundation", "WebKit", "PyObjCTools.AppHelper"))
    except ImportError:
        return False
    st: dict[str, Any] = {"wv": None, "running": False, "url": "", "title": "", "visible": False, "x": 0.0, "y": 0.0, "w": 800.0, "h": 760.0, "scheme": "dark"}
    nav_ev = threading.Event()
    def _sync_meta(wv: Any) -> None:
        u = str(wv.URL().absoluteString() or "") if wv.URL() else ""
        if not u or u == "about:blank":
            return
        st["url"], st["title"] = u, str(wv.title() or u)
        with suppress(Exception):
            ns_win = getattr(win, "native", None)
            if (parent := ns_win.contentView() if ns_win is not None else None) is not None:
                parent.evaluateJavaScript_completionHandler_(f"window.realmNativeBrowserMeta && window.realmNativeBrowserMeta({json.dumps(st['url'])}, {json.dumps(st['title'])});", None)
    class _Delegate(foundation.NSObject):
        def webView_decidePolicyForNavigationAction_decisionHandler_(self, _wv: Any, action: Any, handler: Any) -> None:
            tf = action.targetFrame()
            ok = _url_allowed(_req_url(action), data_dir) if (tf is None or bool(tf.isMainFrame())) else (not _is_local_only(data_dir))
            handler(webkit.WKNavigationActionPolicyAllow if ok else webkit.WKNavigationActionPolicyCancel)
        def webView_createWebViewWithConfiguration_forNavigationAction_windowFeatures_(self, wv: Any, _cfg: Any, action: Any, _feat: Any) -> None:
            if _url_allowed(_req_url(action), data_dir):
                wv.loadRequest_(action.request())
            return None
        def webView_didCommitNavigation_(self, wv: Any, _nav: Any) -> None:
            _sync_meta(wv)
        def webView_didFinishNavigation_(self, wv: Any, _nav: Any) -> None:
            _sync_meta(wv)
            nav_ev.set()
        def webView_didFailProvisionalNavigation_withError_(self, _wv: Any, _nav: Any, _err: Any) -> None:
            nav_ev.set()
        def webView_didFailNavigation_withError_(self, _wv: Any, _nav: Any, _err: Any) -> None:
            nav_ev.set()
    delegate = _Delegate.alloc().init()
    _REFS.append(delegate)
    def _ensure_wv() -> Any:
        if st["wv"] is not None:
            return st["wv"]
        ns_win = getattr(win, "native", None)
        if (parent := ns_win.contentView() if ns_win is not None else None) is None:
            return None
        cfg = webkit.WKWebViewConfiguration.alloc().init()
        cfg.setWebsiteDataStore_(webkit.WKWebsiteDataStore.nonPersistentDataStore())
        wv = webkit.WKWebView.alloc().initWithFrame_configuration_(appkit.NSMakeRect(0, 0, 800, 760), cfg)
        wv.setCustomUserAgent_(_UA)
        wv.setNavigationDelegate_(delegate)
        wv.setUIDelegate_(delegate)
        wv.setHidden_(True)
        parent.addSubview_positioned_relativeTo_(wv, appkit.NSWindowAbove, None)
        st["wv"] = wv
        _REFS.append(wv)
        return wv
    def _apply_frame() -> None:
        if (wv := _ensure_wv()) is None or (parent := wv.superview()) is None:
            return
        bounds = parent.bounds()
        x, y, w, h = float(st["x"]), float(st["y"]), max(1.0, float(st["w"])), max(1.0, float(st["h"]))
        fy = y if bool(parent.isFlipped()) else max(0.0, float(bounds.size.height) - y - h)
        wv.setFrame_(appkit.NSMakeRect(x, fy, w, h))
        with suppress(Exception):
            wv.setAppearance_(appkit.NSAppearance.appearanceNamed_(appkit.NSAppearanceNameAqua if st["scheme"] == "light" else appkit.NSAppearanceNameDarkAqua))
        wv.setHidden_(not (st["visible"] and st["running"] and w >= 120 and h >= 120))
    def _eval(script: str, timeout: float = 4.0) -> Any:
        done, box = threading.Event(), {"val": None}
        def _cb(res: Any, _err: Any) -> None:
            box["val"] = res
            done.set()
        app_helper.callAfter(lambda: (wv.evaluateJavaScript_completionHandler_(script, _cb) if (wv := _ensure_wv()) is not None else done.set()))
        done.wait(timeout=timeout)
        return box["val"]
    def _refresh() -> tuple[str, str]:
        raw = _eval("JSON.stringify({url:location.href,title:document.title})", timeout=1.5)
        if isinstance(raw, str) and raw.startswith("{"):
            with suppress(ValueError):
                m = json.loads(raw)
                st["url"], st["title"] = str(m.get("url") or st["url"]), str(m.get("title") or st["title"])
        return str(st["url"]), str(st["title"])
    def _navigate(url: str) -> tuple[str, str]:
        nav_ev.clear()
        st["running"], st["url"] = True, url
        def _go() -> None:
            if (wv := _ensure_wv()) is None or (ns_u := foundation.NSURL.URLWithString_(url)) is None:
                nav_ev.set()
                return
            _apply_frame()
            wv.loadRequest_(foundation.NSURLRequest.requestWithURL_(ns_u))
        app_helper.callAfter(_go)
        nav_ev.wait(timeout=2.6)
        return _refresh()
    def _nav_step(action: str) -> None:
        nav_ev.clear()
        def _step() -> None:
            wv = _ensure_wv()
            if wv is None or (action == "back" and not wv.canGoBack()) or (action == "forward" and not wv.canGoForward()):
                nav_ev.set()
            else:
                (wv.goBack if action == "back" else (wv.goForward if action == "forward" else wv.reload))()
        app_helper.callAfter(_step)
        nav_ev.wait(timeout=2.0)
    def _close() -> None:
        st.update({"running": False, "url": "", "title": ""})
        app_helper.callAfter(lambda: (wv.setHidden_(True), (u := foundation.NSURL.URLWithString_("about:blank")) and wv.loadRequest_(foundation.NSURLRequest.requestWithURL_(u))) if (wv := st.get("wv")) is not None else None)
    native_browser.register_provider({
        "is_running": lambda: bool(st["running"]), "navigate": _navigate, "nav_step": _nav_step, "refresh_meta": _refresh, "close": _close,
        "snapshot": lambda: {"running": bool(st["running"]), "native": True, "browser_name": "WebKit Native", "viewport_w": int(st["w"]), "viewport_h": int(st["h"]), "url": str(st["url"]) if st["running"] else "", "title": str(st["title"]) if st["running"] else "", "screenshot_b64": ""},
        "set_bounds": lambda vis, x, y, w, h, sc: (st.update({"visible": vis, "x": x, "y": y, "w": w, "h": h, "scheme": sc}), app_helper.callAfter(_apply_frame)),
        "interact": lambda k, x, y, txt, key, dx, dy: _eval(native_browser.build_dom_interact_js(k, x, y, txt, key, dx, dy), timeout=2.5), "run_js": lambda js: _eval(js, timeout=1.2),
        "extract_rendered_dom": lambda: {"url": str(st["url"]), "title": str(st["title"]), "raw_html": str(_eval("document.documentElement.outerHTML", timeout=3.0) or "")[:350_000]},
        "extract_interactive_elements": lambda: json.loads(raw) if isinstance((raw := _eval(native_browser.A11Y_SNAPSHOT_JS, timeout=3.0)), str) and raw.startswith("{") else {"url": str(st["url"]), "title": str(st["title"]), "text": "", "targets": []},
    })
    return True
