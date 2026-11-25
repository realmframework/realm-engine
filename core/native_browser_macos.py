"""Multi-tab native 120Hz macOS WKWebView child subviews with persistent isolated cookie store."""
from __future__ import annotations

import importlib
import json
import sys
import threading
from contextlib import suppress
from pathlib import Path
from typing import Any

from core import native_browser
from core.native_browser_store import (
    apply_tab_frames,
    build_meta_sync_js,
    build_native_snapshot,
    create_child_webview,
    dispose_webview,
    ephemeral_data_store,
    make_wk_delegate,
    persistent_data_store,
)

_REFS: list[Any] = []


def attach_native_browser(win: Any, data_dir: Path) -> bool:
    """Attach multi-tab persistent-profile child WKWebViews inside the macOS pywebview window."""
    if sys.platform != "darwin":
        return False
    try:
        appkit, foundation, webkit, app_helper = (importlib.import_module(m) for m in ("AppKit", "Foundation", "WebKit", "PyObjCTools.AppHelper"))
    except ImportError:
        return False
    st: dict[str, Any] = {
        "seq": 1, "active_id": "bt_1", "data_store": None,
        "tabs": [{"id": "bt_1", "wv": None, "url": "", "title": "", "running": False, "private": False}],
        "visible": False, "x": 0.0, "y": 0.0, "w": 800.0, "h": 760.0, "scheme": "dark",
    }
    nav_ev = threading.Event()
    def _active() -> dict[str, Any]:
        return next((tb for tb in st["tabs"] if tb["id"] == st["active_id"]), st["tabs"][0])
    def _push_ui(tb: dict[str, Any]) -> None:
        with suppress(Exception):
            if (ns_win := getattr(win, "native", None)) is not None and (parent := ns_win.contentView()) is not None:
                parent.evaluateJavaScript_completionHandler_(build_meta_sync_js(st, _active(), tb), None)
    def _sync_meta(wv: Any) -> None:
        u = str(wv.URL().absoluteString() or "") if wv.URL() else ""
        if not u or u == "about:blank":
            return
        tb = next((x for x in st["tabs"] if x["wv"] is wv), None) or _active()
        tb["url"], tb["title"], tb["running"] = u, str(wv.title() or u), True
        _push_ui(tb)
    def _ensure_wv(tb: dict[str, Any]) -> Any:
        if tb["wv"] is not None:
            return tb["wv"]
        ns_win = getattr(win, "native", None)
        if (parent := ns_win.contentView() if ns_win is not None else None) is None:
            return None
        if tb.get("private"):
            tb["store"] = store = tb.get("store") or ephemeral_data_store(webkit)
        else:
            if st["data_store"] is None:
                st["data_store"] = persistent_data_store(webkit, foundation, data_dir)
                _REFS.append(st["data_store"])
            store = st["data_store"]
        tb["wv"] = wv = create_child_webview(appkit, webkit, parent, store, delegate)
        _REFS.append(wv)
        return wv
    def _apply_frames() -> None:
        apply_tab_frames(appkit, st, _active(), _ensure_wv)
    def _new_tab(url: str = "", private: bool = False) -> None:
        st["seq"] = int(st["seq"]) + 1
        tb: dict[str, Any] = {"id": (tid := f"bt_{st['seq']}"), "wv": None, "url": url, "title": url, "running": bool(url), "private": bool(private)}
        st["tabs"].append(tb)
        st["active_id"] = tid
        app_helper.callAfter(lambda: (_apply_frames(), _push_ui(tb)))
        if url:
            _navigate(url)
    delegate = make_wk_delegate(foundation, webkit, data_dir, _sync_meta, nav_ev.set, lambda u, wv: threading.Thread(target=_new_tab, args=(u, any(x["wv"] is wv and x.get("private") for x in st["tabs"])), daemon=True).start())
    _REFS.append(delegate)
    def _eval(script: str, timeout: float = 4.0) -> Any:
        done, box, tb = threading.Event(), {"val": None}, _active()
        def _cb(res: Any, _err: Any) -> None:
            box["val"] = res
            done.set()
        app_helper.callAfter(lambda: (wv.evaluateJavaScript_completionHandler_(script, _cb) if (wv := _ensure_wv(tb)) is not None else done.set()))
        done.wait(timeout=timeout)
        return box["val"]
    def _refresh() -> tuple[str, str]:
        tb = _active()
        if not tb["running"]:
            return "", ""
        raw = _eval("JSON.stringify({url:location.href,title:document.title})", timeout=1.5)
        if isinstance(raw, str) and raw.startswith("{"):
            with suppress(ValueError):
                m = json.loads(raw)
                tb["url"], tb["title"] = str(m.get("url") or tb["url"]), str(m.get("title") or tb["title"])
        return str(tb["url"]), str(tb["title"])
    def _navigate(url: str) -> tuple[str, str]:
        nav_ev.clear()
        tb = _active()
        tb["running"], tb["url"] = True, url
        def _go() -> None:
            if (wv := _ensure_wv(tb)) is None or (ns_u := foundation.NSURL.URLWithString_(url)) is None:
                nav_ev.set()
                return
            _apply_frames()
            wv.loadRequest_(foundation.NSURLRequest.requestWithURL_(ns_u))
        app_helper.callAfter(_go)
        nav_ev.wait(timeout=2.6)
        return _refresh()
    def _nav_step(action: str) -> None:
        nav_ev.clear()
        tb = _active()
        def _step() -> None:
            wv = tb["wv"]
            if wv is None or (action == "back" and not wv.canGoBack()) or (action == "forward" and not wv.canGoForward()):
                nav_ev.set()
            else:
                (wv.goBack if action == "back" else (wv.goForward if action == "forward" else wv.reload))()
        app_helper.callAfter(_step)
        nav_ev.wait(timeout=2.0)
    def _switch_tab(tid: str) -> None:
        if any(tb["id"] == tid for tb in st["tabs"]):
            st["active_id"] = tid
            app_helper.callAfter(_apply_frames)
    def _close_tab(tid: str) -> None:
        idx = next((i for i, tb in enumerate(st["tabs"]) if tb["id"] == tid), -1)
        if idx < 0:
            return
        wv = st["tabs"].pop(idx).get("wv")
        if not st["tabs"]:
            st["seq"] = int(st["seq"]) + 1
            st["tabs"].append({"id": f"bt_{st['seq']}", "wv": None, "url": "", "title": "", "running": False, "private": False})
        if st["active_id"] == tid:
            st["active_id"] = st["tabs"][min(idx, len(st["tabs"]) - 1)]["id"]
        app_helper.callAfter(lambda: (dispose_webview(foundation, wv), _apply_frames()))
    native_browser.register_provider({
        "is_running": lambda: bool(_active()["running"]), "navigate": _navigate, "nav_step": _nav_step, "refresh_meta": _refresh,
        "new_tab": _new_tab, "switch_tab": _switch_tab, "close_tab": _close_tab, "close": lambda: _close_tab(str(st["active_id"])),
        "snapshot": lambda: build_native_snapshot(st, _active()),
        "set_bounds": lambda vis, x, y, w, h, sc: (st.update({"visible": vis, "x": x, "y": y, "w": w, "h": h, "scheme": sc}), app_helper.callAfter(_apply_frames)),
        "interact": lambda k, x, y, txt, key, dx, dy: _eval(native_browser.build_dom_interact_js(k, x, y, txt, key, dx, dy), timeout=2.5),
        "run_js": lambda js: _eval(js, timeout=1.2), "eval_js": lambda js: _eval(js, timeout=1.5),
        "extract_rendered_dom": lambda: {"url": str(_active()["url"]), "title": str(_active()["title"]), "raw_html": str(_eval("document.documentElement.outerHTML", timeout=3.0) or "")[:350_000]},
        "extract_interactive_elements": lambda: json.loads(raw) if isinstance((raw := _eval(native_browser.A11Y_SNAPSHOT_JS, timeout=3.0)), str) and raw.startswith("{") else {"url": str(_active()["url"]), "title": str(_active()["title"]), "text": "", "targets": []},
    })
    return True
