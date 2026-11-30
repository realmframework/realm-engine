"""Authoritative browser-process page metadata & isolated-world autofill helpers for CDP sessions."""

from __future__ import annotations

from typing import Any

from core import vault_store


def parse_meta_response(res_item: dict[str, object]) -> tuple[str, str] | None:
    """Extract trusted (url, title) returned by Electron's browser-process Realm.getPageMeta."""
    raw_url = res_item.get("url")
    if isinstance(raw_url, str):
        return raw_url, str(res_item.get("title") or "")
    tree = res_item.get("frameTree")
    if isinstance(tree, dict) and isinstance((frame := tree.get("frame")), dict) and isinstance((f_url := frame.get("url")), str):
        return f_url, ""
    return None


def apply_meta(sess: dict[str, Any], tabs_mod: Any, res_item: dict[str, object]) -> tuple[str, str]:
    parsed = parse_meta_response(res_item)
    tb = tabs_mod.active_tab(sess)
    if parsed is not None:
        tb["url"], tb["title"] = parsed
        tabs_mod.sync_session_from_active(sess)
    return str(tb["url"]), str(tb["title"])


def fetch_page_meta(sess: dict[str, Any], ws_url: str, cdp_mod: Any, tabs_mod: Any) -> tuple[str, str]:
    """Read authoritative URL/title from Electron browser process, falling back to CDP Page.getFrameTree."""
    try:
        res = cdp_mod.cdp_send_batch(ws_url, [("Realm.getPageMeta", {})])[0]
        if parse_meta_response(res) is not None:
            return apply_meta(sess, tabs_mod, res)
    except (OSError, RuntimeError):
        pass
    tree = cdp_mod.cdp_send_batch(ws_url, [("Page.getFrameTree", {})])[0]
    return apply_meta(sess, tabs_mod, tree)


def wait_navigation_ready(ws_url: str, prev_url: str, cdp_mod: Any, *, max_polls: int = 14) -> None:
    """Wait until Electron finishes committing and loading a Page.navigate (never breaking on the old page)."""
    import time
    for tick in range(max_polls):
        time.sleep(0.24)
        try:
            batch = cdp_mod.cdp_send_batch(ws_url, [("Realm.getPageMeta", {}), ("Runtime.evaluate", {"expression": "document.readyState", "returnByValue": True})])
        except (OSError, RuntimeError):
            break
        meta, ev = batch[0] if batch else {}, batch[1] if len(batch) > 1 else {}
        live_url = str(meta.get("url") or "") if isinstance(meta, dict) else ""
        loading = bool(meta.get("loading")) if isinstance(meta, dict) and "loading" in meta else None
        ready = str(r.get("value") or "") if isinstance((r := ev.get("result") if isinstance(ev, dict) else None), dict) else ""
        committed = bool(live_url and live_url != "about:blank" and (live_url != prev_url or tick >= 2))
        if loading is False and committed and ready == "complete":
            time.sleep(0.15)
            return
        if loading is None and ready in {"interactive", "complete"} and (committed or not live_url):
            return
        if committed and tick >= 8 and ready in {"interactive", "complete"}:
            return


def capture_state(sess: dict[str, Any], ws_url: str, cdp_mod: Any, tabs_mod: Any) -> None:
    """Atomically capture browser-process metadata and a bounded JPEG screenshot."""
    clip = tabs_mod.screenshot_clip(sess)
    res = cdp_mod.cdp_send_batch(ws_url, [("Realm.getPageMeta", {}), ("Page.captureScreenshot", {"format": "jpeg", "quality": 84, "clip": clip})])
    if parse_meta_response(res[0]) is not None:
        apply_meta(sess, tabs_mod, res[0])
    else:
        fetch_page_meta(sess, ws_url, cdp_mod, tabs_mod)
    tabs_mod.active_tab(sess)["screenshot_b64"] = str(res[1].get("data") or "")
    tabs_mod.sync_session_from_active(sess)


def autofill_origin_cdp(
    sess: dict[str, Any], ws_url: str, entry_origin: str, username: str, password: str, cdp_mod: Any, tabs_mod: Any,
) -> tuple[str, str, str]:
    """Verify live browser-process origin and run autofill inside Electron's isolated world."""
    live_url, _ = fetch_page_meta(sess, ws_url, cdp_mod, tabs_mod)
    expected = vault_store.require_autofill_origin(entry_origin, live_url)
    script = vault_store.build_autofill_js(username, password, expected)
    res = cdp_mod.cdp_send_batch(ws_url, [("Realm.autofillOrigin", {"expectedOrigin": expected, "script": script})])[0]
    return str(res.get("status") or ""), expected, live_url
