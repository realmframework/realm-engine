"""Exercise the native background activity from the desktop settings entry point."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from core import desktop_activity, desktop_tray


def test_native_menu_bar_activity_requires_opt_in_and_releases_on_disable_or_quit(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    activity = object()
    started: list[int] = []
    ended: list[object] = []

    def begin(flags: int, _reason: str) -> object:
        started.append(flags)
        return activity

    info = SimpleNamespace(beginActivityWithOptions_reason_=begin, endActivity_=ended.append)
    foundation = SimpleNamespace(
        NSProcessInfo=SimpleNamespace(processInfo=lambda: info),
        NSActivityUserInitiatedAllowingIdleSystemSleep=0xEFFFFF,
        NSActivityAutomaticTerminationDisabled=0x8000,
        NSActivitySuddenTerminationDisabled=0x4000,
    )
    monkeypatch.setattr(desktop_activity.sys, "platform", "darwin")
    monkeypatch.setattr(desktop_activity.importlib, "import_module", lambda name: foundation if name == "Foundation" else None)
    (tmp_path / "workspace.json").write_text('{"minimize_to_tray":"false"}', encoding="utf-8")
    desktop_activity.start_profile(tmp_path, desktop_tray.is_minimize_to_tray_enabled)
    try:
        assert not started
        desktop_activity.update_preference(tmp_path / "other", True)
        assert not started
        route = "/api/workspace/appearance"
        assert area_client.post(route, json={"minimize_to_tray": "true"}).status_code == 422
        assert not started
        assert area_client.post(route, json={"minimize_to_tray": True}).status_code == 200
        assert area_client.post(route, json={"minimize_to_tray": True}).status_code == 200
        assert started == [0xEF3FFF]
        assert area_client.post(route, json={"minimize_to_tray": False}).status_code == 200
        assert ended == [activity]
        assert area_client.post(route, json={"minimize_to_tray": True}).status_code == 200
    finally:
        desktop_activity.stop_profile(tmp_path)
    assert ended == [activity, activity]
    assert area_client.post(route, json={"minimize_to_tray": True}).status_code == 200
    assert len(started) == 2
