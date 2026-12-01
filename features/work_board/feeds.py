"""SSRF-pinned read-only external .ics / webcal:// calendar feed subscriptions."""

from __future__ import annotations

import socket
from collections.abc import Callable, Mapping
from pathlib import Path
from urllib.parse import urljoin

import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import Field

from core import json_store
from core.contracts import StrictModel, WorkspaceConfig
from core.http_body import identity_headers, read_capped
from core.net_security import resolve_pinned_url
from core.version import APP_VERSION
from core.work_contracts import CalendarEvent, CalendarFeed, WorkBoardState
from features.work_board import ics_codec, store

_FEED_PORTS = frozenset({80, 443})
_MAX_ICS_BYTES = 4 * 1024 * 1024


class CalendarFeedCreateBody(StrictModel):
    name: str = Field(..., min_length=1, max_length=100)
    url: str = Field(..., min_length=8, max_length=1000)
    color: str = Field(default="#4BB8E8", pattern=r"^#[0-9A-Fa-f]{6}$")


def normalize_feed_url(raw_url: str, *, resolve_dns: bool = True) -> str:
    """Normalize webcal:// to https:// and validate public IP via unified SSRF guard."""
    clean = (raw_url or "").strip()
    if clean.lower().startswith("webcal://"):
        clean = "https://" + clean[9:]
    url, _, _, _ = resolve_pinned_url(clean, allow_private=False, allowed_ports=_FEED_PORTS, resolve_dns=resolve_dns, resolver=socket.getaddrinfo)
    return url


def fetch_ics_feed_text(raw_url: str, timeout: float = 12.0) -> str:
    """Fetch a read-only public .ics feed with per-hop IP pinning and a 4 MiB streaming cap."""
    current = normalize_feed_url(raw_url, resolve_dns=False)
    headers = {"User-Agent": f"REALM-Engine/{APP_VERSION} (+read-only-ics)", "Accept": "text/calendar,text/plain;q=0.9", "Connection": "close"}
    for _ in range(4):
        current, pinned, host_hdr, sni_host = resolve_pinned_url(current, allow_private=False, allowed_ports=_FEED_PORTS, resolve_dns=True, resolver=socket.getaddrinfo)
        ext = {"sni_hostname": sni_host} if current.startswith("https://") else {}
        with httpx.Client(trust_env=False, follow_redirects=False, timeout=timeout) as client:
            with client.stream("GET", pinned, headers=identity_headers({**headers, "Host": host_hdr}), extensions=ext) as resp:
                if resp.status_code in {301, 302, 303, 307, 308} and (loc := resp.headers.get("location")):
                    current = urljoin(current, loc)
                    continue
                if resp.status_code >= 400:
                    raise RuntimeError(f"Calendar feed returned HTTP {resp.status_code}")
                return read_capped(resp, _MAX_ICS_BYTES).decode("utf-8", errors="replace")
    raise RuntimeError("Calendar feed redirected too many times.")


def sync_feed_into_state(state: WorkBoardState, feed: CalendarFeed, parsed: list[CalendarEvent]) -> tuple[WorkBoardState, int]:
    """Replace read-only events for feed.id with freshly parsed VEVENTs (never touches local events)."""
    kept = [e for e in state.events if e.feed_id != feed.id]
    existing_uids = {e.uid for e in kept if e.uid}
    tagged = [e.model_copy(update={"read_only": True, "feed_id": feed.id}) for e in parsed if not e.uid or e.uid not in existing_uids][:500]
    now = json_store.utc_now()
    next_feeds = [f.model_copy(update={"last_synced_at": now}) if f.id == feed.id else f for f in state.feeds]
    return state.model_copy(update={"events": [*kept, *tagged][:2000], "feeds": next_feeds}), len(tagged)


def register_feed_routes(
    router: APIRouter,
    area_and_path: Callable[[Request | None], tuple[WorkspaceConfig, Path]],
    payload_fn: Callable[[WorkBoardState, str, Mapping[str, object] | None], dict[str, object]],
) -> None:
    """Attach read-only external .ics feed CRUD & sync endpoints to the Work Board router."""

    def verify_scope(request: Request, path: Path) -> None:
        now_cfg, now_path = area_and_path(request)
        if now_path != path or now_cfg.strict_local_only:
            raise HTTPException(status_code=409, detail="Workspace or network policy changed during calendar sync.")

    @router.post("/api/work-board/calendar/feeds")
    def add_feed(request: Request, body: CalendarFeedCreateBody) -> dict[str, object]:
        cfg, path = area_and_path(request)
        try:
            url = normalize_feed_url(body.url, resolve_dns=False)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        parsed: list[CalendarEvent] | None = None
        if not cfg.strict_local_only:
            try:
                parsed = ics_codec.import_ics(fetch_ics_feed_text(url))
            except (ValueError, RuntimeError, httpx.HTTPError):
                pass
        with json_store.store_lock(path):
            state = store.load_board(path)
            if len(state.feeds) >= 24:
                raise HTTPException(status_code=400, detail="Maximum of 24 calendar subscriptions reached.")
            feed = CalendarFeed(id=store.new_id("feed"), name=body.name.strip(), url=url, color=body.color)
            next_state = state.model_copy(update={"feeds": [*state.feeds, feed]})
            synced = 0
            if parsed is not None:
                verify_scope(request, path)
                next_state, synced = sync_feed_into_state(next_state, feed, parsed)
            saved = store.save_board(next_state, path)
            return payload_fn(saved, cfg.knowledge_dir, {"feed": feed.model_dump(), "synced_count": synced})

    @router.post("/api/work-board/calendar/feeds/{feed_id}/sync")
    def sync_feed(request: Request, feed_id: str) -> dict[str, object]:
        cfg, path = area_and_path(request)
        if cfg.strict_local_only:
            raise HTTPException(status_code=403, detail="External calendar feed sync is blocked while Strict Local-Only Lock is ON.")
        with json_store.store_lock(path):
            state = store.load_board(path)
            feed = next((f for f in state.feeds if f.id == feed_id), None)
            if feed is None:
                raise HTTPException(status_code=404, detail="Calendar feed not found")
        try:
            parsed = ics_codec.import_ics(fetch_ics_feed_text(feed.url))
        except (ValueError, RuntimeError, httpx.HTTPError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        verify_scope(request, path)
        with json_store.store_lock(path):
            state = store.load_board(path)
            if not any(f.id == feed.id and f.url == feed.url for f in state.feeds):
                raise HTTPException(status_code=409, detail="Calendar feed changed during sync.")
            next_state, count = sync_feed_into_state(state, feed, parsed)
            saved = store.save_board(next_state, path)
            return payload_fn(saved, cfg.knowledge_dir, {"synced_count": count})

    @router.delete("/api/work-board/calendar/feeds/{feed_id}")
    def delete_feed(request: Request, feed_id: str) -> dict[str, object]:
        cfg, path = area_and_path(request)
        with json_store.store_lock(path):
            state = store.load_board(path)
            if not any(f.id == feed_id for f in state.feeds):
                raise HTTPException(status_code=404, detail="Calendar feed not found")
            next_state = state.model_copy(update={"feeds": [f for f in state.feeds if f.id != feed_id], "events": [e for e in state.events if e.feed_id != feed_id]})
            saved = store.save_board(next_state, path)
            return payload_fn(saved, cfg.knowledge_dir, {"deleted": True})
