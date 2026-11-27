"""Tests for Workspace Open Tabs persistence, UI markers & public-mode isolation."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app
from features.ui.test_client_js_safety import _run_node
from features.ui.workbench_tabs_script import WORKBENCH_TABS_SCRIPT
from features.ui.workspace_session_script import WORKSPACE_SESSION_SCRIPT


def test_session_restore_uses_the_default_for_a_blank_tab_and_awaits_a_saved_chat() -> None:
    _run_node(
        WORKBENCH_TABS_SCRIPT
        + WORKSPACE_SESSION_SCRIPT
        + """
const assert = require("node:assert/strict");
const document = { getElementById: () => null };
let activeAgentId = "lisbeth", currentChatId = null, areaVersion = 0, openChatOp = 0;
let tabs = [{ kind: "chat", chat_id: "", agent_id: "erika" }];
const savedChats = [{ chat_id: "saved", title: "Saved chat" }];
const safeStorageGet = () => null;
const safeJson = response => response.payload;
const fetch = async () => ({ ok: true, payload: { tabs } });
const resetHome = () => { activeAgentId = "lisbeth"; currentChatId = null; };
const selectAgentUI = () => assert.fail("Restoring a blank tab changed the saved default");
renderCenterChatTabs = () => {};
syncCenterTabbarVisibility = () => {};
let loadSaved;
const openSavedChat = () => new Promise(resolve => {
  loadSaved = () => { activeAgentId = "mikael"; currentChatId = "saved"; resolve(); };
});

(async () => {
  await restoreWorkspaceSession("free_chat", true);
  assert.equal(activeAgentId, "lisbeth");
  assert.equal(buildWorkspaceSessionPayload("free_chat").tabs[0].agent_id, "");
  tabs = [{ kind: "chat", chat_id: "saved", agent_id: "erika" }];
  const restoring = restoreWorkspaceSession("free_chat", true);
  await new Promise(resolve => setImmediate(resolve));
  assert(wsSessionRestoring);
  loadSaved();
  await restoring;
  assert(!wsSessionRestoring);
  assert.equal(activeAgentId, "mikael");
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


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
