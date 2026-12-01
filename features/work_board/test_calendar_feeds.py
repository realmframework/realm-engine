"""Tests for Read-Only External .ics / webcal:// Calendar Feeds & SSRF/Local-Only Lock enforcement."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from features.work_board import feeds
from features.work_board import router as wb_router

SAMPLE_ICS = (
    "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"
    "BEGIN:VEVENT\r\nUID:ext-sync-1@example.com\r\nDTSTART:20261124T093000\r\nDTEND:20261124T100000\r\n"
    "SUMMARY:Client Architecture Sync\r\nDESCRIPTION:Review v0.10 roadmap\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
)


def _client(tmp_path: Path, *, local_only: bool) -> TestClient:
    app = FastAPI()
    cfg = WorkspaceConfig(knowledge_dir="kb", strict_local_only=local_only)
    app.include_router(wb_router.build_router(lambda: cfg, lambda *_a: "", None, None, lambda: tmp_path))
    return TestClient(app)


def test_feed_url_normalization_and_ssrf_block() -> None:
    assert feeds.normalize_feed_url("webcal://calendar.example.com/team.ics", resolve_dns=False) == "https://calendar.example.com/team.ics"
    with pytest.raises(ValueError):
        feeds.normalize_feed_url("http://127.0.0.1/private.ics", resolve_dns=False)
    with pytest.raises(ValueError):
        feeds.normalize_feed_url("http://169.254.169.254/latest/meta-data", resolve_dns=False)


def test_feed_crud_local_lock_and_readonly_sync(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Local-Only Lock permits saving the URL but blocks remote sync (403)
    locked = _client(tmp_path, local_only=True)
    add = locked.post("/api/work-board/calendar/feeds", json={"name": "Work iCal", "url": "webcal://calendar.example.com/work.ics"})
    assert add.status_code == 200 and add.json()["feed"]["url"] == "https://calendar.example.com/work.ics"
    feed_id = add.json()["feed"]["id"]
    assert locked.post(f"/api/work-board/calendar/feeds/{feed_id}/sync").status_code == 403

    # With Local-Only Lock OFF, sync pulls read-only events cleanly without clobbering local events
    monkeypatch.setattr(feeds, "fetch_ics_feed_text", lambda _u: SAMPLE_ICS)
    open_client = _client(tmp_path, local_only=False)
    ev_local = open_client.post("/api/work-board/events", json={"title": "Local Deep Work", "date": "2026-11-24"})
    assert ev_local.status_code == 200
    sync = open_client.post(f"/api/work-board/calendar/feeds/{feed_id}/sync")
    assert sync.status_code == 200 and sync.json()["synced_count"] == 1
    evs = sync.json()["events"]
    assert any(e["title"] == "Local Deep Work" and e["read_only"] is False for e in evs)
    assert any(e["title"] == "Client Architecture Sync" and e["read_only"] is True and e["feed_id"] == feed_id for e in evs)

    # Deleting feed removes only its read-only synced events
    dl = open_client.delete(f"/api/work-board/calendar/feeds/{feed_id}")
    assert dl.status_code == 200 and len(dl.json()["feeds"]) == 0
    assert [e["title"] for e in dl.json()["events"]] == ["Local Deep Work"]
