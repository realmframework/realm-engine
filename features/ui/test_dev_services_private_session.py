"""Tests for Workspace Open Tabs persistence, UI markers & public-mode isolation."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_workspace_session_persistence_public_isolation_and_ui_markers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    payload = {
        "scope": "baupass_repo",
        "tabs": [
            {"kind": "file", "doc_id": "README.md", "title": "README.md", "md_mode": "preview", "pinned": True},
            {"kind": "chat", "chat_id": "chat_42", "title": "API debug", "agent_id": "lisbeth"},
        ],
        "active_index": 1,
        "browser_open": True,
        "browser_tabs": [{"url": "http://localhost:3000", "title": "BauPass UI"}],
        "browser_active_index": 0,
    }
    assert client.put("/api/workspace/session", json=payload).status_code == 200
    loaded = client.get("/api/workspace/session?scope=baupass_repo").json()
    assert len(loaded["tabs"]) == 2 and loaded["active_index"] == 1 and loaded["browser_tabs"][0]["url"] == "http://localhost:3000"
    assert client.get("/api/workspace/session?scope=other_ws").json()["tabs"] == []

    # Model & Voice preferences persist on disk in workspace.json (surviving localStorage wipes/rebuilds)
    ap = client.post(
        "/api/workspace/appearance",
        json={
            "preferred_provider": "kimi",
            "preferred_model": "kimi-k2",
            "preferred_tts_model": "phonon:latest",
            "preferred_tts_voice": "Zoey",
        },
    )
    assert ap.status_code == 200
    cfg = client.get("/api/workspace").json()["config"]
    assert cfg["preferred_provider"] == "kimi" and cfg["preferred_model"] == "kimi-k2"
    assert cfg["preferred_tts_model"] == "phonon:latest" and cfg["preferred_tts_voice"] == "Zoey"

    html = client.get("/").text
    for marker in (
        'id="pr-tab-services"',
        'id="pr-panel-services"',
        'id="term-services-btn"',
        'id="bp-new-private-tab-btn"',
        'id="bp-private-badge"',
        'id="mlm-open-private"',
        "loadDevServices",
        "restoreWorkspaceSession",
        "wsSessionReady",
    ):
        assert marker in html

    pub = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    assert pub.get("/api/programming/services").status_code == 404
    assert pub.get("/api/workspace/session?scope=baupass_repo").status_code == 404
