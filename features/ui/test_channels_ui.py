"""UI integration & public-mode isolation tests for Opt-In Messaging Channels Bridge."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_public_mode_never_exposes_channels_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    assert client.get("/api/channels").status_code == 404
    assert client.post("/api/channels/capture", json={"text": "500ml water"}).status_code == 404
    assert client.post("/api/channels/webhook", json={"text": "500ml water"}).status_code == 404
    assert client.post("/api/channels/telegram/poll").status_code == 404
    assert client.post("/api/channels/telegram/reply", json={"chat_id": "111", "text": "hi"}).status_code == 404


def test_local_ui_renders_channels_bridge_and_module_toggle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-channels-btn"',
        'data-mod-gate="channels_bridge"',
        'id="channels-modal"',
        'id="ch-tab-inbox"',
        'id="ch-tab-webhook"',
        'id="ch-tab-telegram"',
        'id="ch-sim-form"',
        'id="ch-wh-rot-btn"',
        'id="ch-tg-poll-btn"',
        "openChannelsHub",
        "I18N_CHANNELS",
    ):
        assert marker in html

    # Module toggles cleanly via /api/modules/channels_bridge
    mod = client.patch("/api/modules/channels_bridge", json={"enabled": True})
    assert mod.status_code == 200 and "channels_bridge" in mod.json()["enabled_ids"]

    # Local webhook endpoint works through full http_guard middleware with rotated Bearer token
    rot = client.post("/api/channels/webhook-token/rotate")
    assert rot.status_code == 200
    tok = rot.json()["token"]
    wh = client.post(
        "/api/channels/webhook",
        json={"text": "task: Test local webhook", "channel": "shortcut", "sender": "iPhone"},
        headers={"Authorization": f"Bearer {tok}"},
    )
    assert wh.status_code == 200 and wh.json()["item"]["parsed_actions"][0]["target"] == "work_task"
