"""Built-In Browser service: Multi-Tab, SSRF & Local-Only Lock guards, REALM Tier 3 gates, Clip & Bookmarks."""
from __future__ import annotations

import re
import socket
from collections.abc import Callable
from pathlib import Path

from core import autonomy, linked_vaults, web_clipper
from core import browser_contracts as bc
from core import json_store as js
from core.db import atomic_write_text
from core.net_security import is_safe_loopback_url, resolve_pinned_url
from features.browser_pilot import launcher, session, tabs_cdp

_PORTS = frozenset({80, 443, 8080, 8443})
_SLUG_RE = re.compile(r"[^a-z0-9]+")

def store_path(root: Path, area: str) -> Path:
    return js.area_store_path(area or "knowledge_base", "browser_pilot.json", root)
def load_state(root: Path, area: str) -> bc.BrowserPilotState:
    path = store_path(root, area)
    with js.store_lock(path):
        return js.load_model_json(path, bc.BrowserPilotState, bc.BrowserPilotState)
def _mutate_state(root: Path, area: str, fn: Callable[[bc.BrowserPilotState], None]) -> bc.BrowserPilotState:
    path = store_path(root, area)
    with js.store_lock(path):
        st = js.load_model_json(path, bc.BrowserPilotState, bc.BrowserPilotState)
        fn(st)
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(st, path, bc.BrowserPilotState)
def _normalize_url(raw_url: str) -> str:
    clean = raw_url.strip()
    if clean and "://" not in clean:
        clean = ("http://" if clean.lower().startswith(("localhost", "127.0.0.1", "[::1]")) else "https://") + clean
    return clean
def validate_browser_url(raw_url: str, *, resolve_dns: bool = True) -> str:
    """Allow only public http(s) URLs; block file://, chrome://, localhost & private networks."""
    return resolve_pinned_url(_normalize_url(raw_url), allow_private=False, allowed_ports=_PORTS, resolve_dns=resolve_dns, resolver=socket.getaddrinfo)[0]
def close_session() -> None:
    session.close_session()
def extract_rendered_dom() -> dict[str, str]:
    return session.extract_rendered_dom()
def read_agent_page() -> dict[str, object]:
    snap = session.extract_interactive_elements()
    url = str(snap.get("url") or "")
    if url and url != "about:blank":
        try:
            validate_browser_url(url)
        except ValueError as exc:
            raise PermissionError("The current browser page cannot be shared with the agent.") from exc
    return snap
def get_overview(root: Path, area: str, *, strict_local_only: bool = False) -> dict[str, object]:
    safe_area = area or "knowledge_base"
    st, det, snap = load_state(root, safe_area), launcher.detect_browser_binary(), session.snapshot()
    raw_w, raw_h = snap.get("viewport_w"), snap.get("viewport_h")
    vw = raw_w if isinstance(raw_w, int) and raw_w > 0 else launcher.VIEWPORT_W
    vh = raw_h if isinstance(raw_h, int) and raw_h > 0 else launcher.VIEWPORT_H
    raw_tabs = snap.get("tabs")
    tabs = raw_tabs if isinstance(raw_tabs, list) and raw_tabs else [{"id": "bt_1", "url": snap["url"], "title": snap["title"], "running": bool(snap["running"]), "private": bool(snap.get("private", False))}]
    return {
        "area": safe_area, "strict_local_only": strict_local_only,
        "available_browser": str(snap["browser_name"]) or (det[0] if det else ""),
        "native_mode": bool(snap.get("native", False)), "running": bool(snap["running"]), "private": bool(snap.get("private", False)),
        "viewport_w": vw, "viewport_h": vh, "url": snap["url"], "title": snap["title"],
        "screenshot_b64": snap["screenshot_b64"], "active_tab_id": str(snap.get("active_tab_id") or tabs[0]["id"]),
        "tabs": tabs, "bookmarks": [b.model_dump() for b in st.bookmarks],
        "history": [h.model_dump() for h in st.history], "autonomy": autonomy.get_autonomy_overview(root),
    }
def create_tab(root: Path, area: str, req: bc.BrowserTabCreateRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    session.new_tab(private=req.private)
    if req.url.strip():
        return navigate(root, area, req.url, strict_local_only=strict_local_only, viewport_w=req.viewport_w, viewport_h=req.viewport_h, dpr=req.dpr, color_scheme=req.color_scheme, allow_loopback=req.allow_loopback)
    return get_overview(root, area, strict_local_only=strict_local_only)
def activate_tab(root: Path, area: str, tab_id: str, *, strict_local_only: bool = False) -> dict[str, object]:
    session.switch_tab(tab_id)
    return get_overview(root, area, strict_local_only=strict_local_only)
def close_tab(root: Path, area: str, tab_id: str, *, strict_local_only: bool = False) -> dict[str, object]:
    session.close_tab(tab_id)
    return get_overview(root, area, strict_local_only=strict_local_only)
def navigate(root: Path, area: str, raw_url: str, *, strict_local_only: bool = False, viewport_w: int = 0, viewport_h: int = 0, dpr: float = 0.0, color_scheme: str | None = None, allow_loopback: bool = False) -> dict[str, object]:
    norm = _normalize_url(raw_url)
    is_dev_lo = allow_loopback and is_safe_loopback_url(norm)
    if strict_local_only and not is_dev_lo:
        raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON. Turn off Local-Only Lock in Settings to browse live pages.")
    safe_url = norm if is_dev_lo else validate_browser_url(raw_url)
    final_url, title = session.run_navigate(root, safe_url, viewport_w=viewport_w, viewport_h=viewport_h, dpr=dpr, color_scheme=color_scheme) if (viewport_w or viewport_h or dpr or color_scheme) else session.run_navigate(root, safe_url)
    if not bool(session.snapshot().get("private", False)):
        visit = bc.BrowserHistoryItem(url=final_url[:500], title=title[:200], visited_at=js.utc_now())
        _mutate_state(root, area, lambda st: setattr(st, "history", [visit, *[h for h in st.history if h.url != visit.url]][:60]))
    return get_overview(root, area, strict_local_only=strict_local_only)
def remove_history(root: Path, area: str, url: str | None = None) -> list[bc.BrowserHistoryItem]:
    def remove(state: bc.BrowserPilotState) -> None:
        state.history = [] if url is None else [visit for visit in state.history if visit.url != url]
    return _mutate_state(root, area, remove).history
def resize(root: Path, area: str, req: bc.BrowserResizeRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    if strict_local_only:
        raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
    session.run_resize(req.viewport_w, req.viewport_h, dpr=req.dpr, scheme=req.color_scheme)
    return get_overview(root, area, strict_local_only=strict_local_only)
def interact(root: Path, area: str, req: bc.BrowserInteractRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    if strict_local_only:
        raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
    if req.initiator != "user":
        tier = "tier_1" if req.kind == "scroll" else "tier_3"
        gate = autonomy.evaluate_action(autonomy.load_autonomy_state(root), tier, agent_id=req.agent_id, explicit_approval=req.approved)
        if gate["needs_approval"]:
            return {"needs_approval": True, "gate": gate, "kind": req.kind}
    session.run_interact(req)
    return {"needs_approval": False, "overview": get_overview(root, area, strict_local_only=strict_local_only) if req.capture else None}
def nav_step(root: Path, area: str, action: bc.BrowserNavAction, *, strict_local_only: bool = False) -> dict[str, object]:
    if strict_local_only:
        raise PermissionError("Built-In Browser is blocked while Local-Only Lock is ON.")
    session.run_nav_step(action)
    return get_overview(root, area, strict_local_only=strict_local_only)
def clip_current_page(root: Path, area: str, filename: str = "") -> dict[str, object]:
    dom = session.extract_rendered_dom()
    src_url = dom["url"] or "https://example.com"
    try:
        title, md = web_clipper.html_to_clean_markdown(dom["raw_html"], src_url)
    except ValueError:
        vis = session.extract_interactive_elements()
        title, md = tabs_cdp.fallback_clip_markdown(str(dom.get("title") or vis.get("title") or ""), src_url, str(vis.get("text") or ""))
    safe_area = (area or "knowledge_base").strip()
    area_dir = linked_vaults.resolve_linked_path(safe_area, root) or (root / safe_area)
    if area_dir.is_symlink() or (clips_dir := area_dir / "clips").is_symlink():
        raise ValueError("Workspace or clips folder cannot be a symbolic link.")
    clips_dir.mkdir(parents=True, exist_ok=True)
    slug = _SLUG_RE.sub("-", (filename or title).strip().lower()).strip("-")[:64] or "web-clip"
    target = clips_dir / f"{slug}.md"
    if target.is_symlink():
        raise ValueError("Clip target cannot be a symbolic link.")
    atomic_write_text(target, md)
    return {"title": title, "path": f"clips/{slug}.md", "bytes": len(md.encode("utf-8"))}
def add_bookmark(root: Path, area: str, req: bc.BookmarkCreateRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    url = validate_browser_url(req.url, resolve_dns=False)
    bm = bc.BrowserBookmark(id=js.new_id("bm"), title=req.title.strip(), url=url[:500], created_at=js.utc_now())
    _mutate_state(root, area, lambda st: setattr(st, "bookmarks", [bm, *[b for b in st.bookmarks if b.url != url]][:60]))
    return get_overview(root, area, strict_local_only=strict_local_only)
def delete_bookmark(root: Path, area: str, bm_id: str, *, strict_local_only: bool = False) -> dict[str, object]:
    def _rm(st: bc.BrowserPilotState) -> None:
        if not any(b.id == bm_id for b in st.bookmarks):
            raise KeyError(f"Bookmark not found: {bm_id}")
        st.bookmarks = [b for b in st.bookmarks if b.id != bm_id]
    _mutate_state(root, area, _rm)
    return get_overview(root, area, strict_local_only=strict_local_only)
