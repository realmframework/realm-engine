"""Exercise the deferred frame route without broadening Browser Pilot access."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from features.browser_pilot import cdp_ws, session, stream_routes


def test_frame_fallback_stays_bound_to_active_tab_and_privacy(monkeypatch: pytest.MonkeyPatch) -> None:
    locked, current = True, "bt_1"
    app = FastAPI()
    app.include_router(stream_routes.build_router(lambda: locked))
    client = TestClient(app)
    monkeypatch.setattr(session, "active_stream_target", lambda tab: ("pipe", 480, 600, 2) if tab == current else ("", 0, 0, 1))
    calls: list[str] = []

    def screenshot(address, commands, *, timeout):
        assert address == "pipe"
        assert timeout == 2.0 and commands == [("Page.captureScreenshot", {
            "format": "jpeg", "quality": 84, "clip": {"x": 0, "y": 0, "width": 480, "height": 600, "scale": 1.0},
        })]
        calls.append(address)
        return [{"data": "frame"}]

    monkeypatch.setattr(cdp_ws, "cdp_send_batch", screenshot)
    assert client.get("/frame", params={"tab_id": current}).status_code == 403
    locked = False
    assert client.get("/frame", params={"tab_id": "bt_2"}).status_code == 409
    assert not calls
    assert client.get("/frame", params={"tab_id": current}).json() == {"data": "frame"}
    assert calls == ["pipe"]
