"""UI marker, settings persistence, API & public-mode isolation tests for REALM Agentic Harness Core."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from features.ui import app as ui_app
from features.ui import workspace


def _local_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    kb = tmp_path / "knowledge_base"
    kb.mkdir(parents=True)
    (kb / "AGENTS.md").write_text("# Workspace Rules\nAlways run pytest before finishing.\n", encoding="utf-8")
    (kb / "hello.md").write_text("# Hello\nWorld\n", encoding="utf-8")
    monkeypatch.setattr(workspace, "REPO_ROOT", tmp_path)
    cfg = WorkspaceConfig(knowledge_dir="knowledge_base", active_dirs=["knowledge_base"])
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", cfg)
    monkeypatch.setattr(ui_app, "AUTO_EMBED", False)
    return TestClient(ui_app.app)


def test_harness_ui_markers_and_routes_local(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _local_client(tmp_path, monkeypatch)
    html = client.get("/").text
    for marker in (
        'id="cp-options-btn"',
        'id="cp-options-popover"',
        'id="cp-workspace-tools-toggle"',
        'id="hr-auto-verify"',
        'id="hr-worktree-toggle"',
        'id="hr-hooks-btn"',
        'id="pr-tab-hooks"',
        'id="hr-hook-form"',
        'id="cfg-shortcuts-toggle"',
        'id="cfg-util-provider"',
        'id="cfg-util-model"',
        "bindHarnessUX",
        "I18N_HARNESS",
    ):
        assert marker in html, f"Missing UI marker: {marker}"
    assert 'id="cp-mode-chat"' not in html and 'id="cp-mode-agent"' not in html

    st = client.get("/api/harness/status")
    assert st.status_code == 200
    body = st.json()
    assert body["rules"]["found"] is True
    assert body["rules"]["filename"] == "AGENTS.md"
    assert len(body["hooks"]) >= 3

    created = client.post(
        "/api/harness/hooks",
        json={
            "label": "Protect lockfiles",
            "event": "pre_tool",
            "action": "deny",
            "tool_pattern": "edit_file|write_file",
            "path_pattern": "*.lock",
            "enabled": True,
        },
    )
    assert created.status_code == 200
    hook_id = created.json()["rule"]["id"]

    toggled = client.patch(f"/api/harness/hooks/{hook_id}", json={"enabled": False})
    assert toggled.status_code == 200
    assert any(h["id"] == hook_id and h["enabled"] is False for h in toggled.json()["hooks"])

    deleted = client.delete(f"/api/harness/hooks/{hook_id}")
    assert deleted.status_code == 200
    assert all(h["id"] != hook_id for h in deleted.json()["hooks"])

    trust = client.post("/api/harness/rules/trust", json={"area": "knowledge_base", "trusted": True})
    assert trust.status_code == 200
    assert trust.json()["ok"] is True

    app_upd = client.post(
        "/api/workspace/appearance",
        json={"shortcuts_enabled": False, "utility_provider": "ollama", "utility_model": "qwen3:4b"},
    )
    assert app_upd.status_code == 200
    cfg_out = app_upd.json()["config"]
    assert cfg_out["shortcuts_enabled"] is False
    assert cfg_out["utility_provider"] == "ollama"
    assert cfg_out["utility_model"] == "qwen3:4b"


def test_harness_routes_blocked_in_public_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    kb = tmp_path / "knowledge_base"
    kb.mkdir(parents=True)
    (kb / "intro.md").write_text("# Public\nRead-only\n", encoding="utf-8")
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    monkeypatch.setattr(workspace, "REPO_ROOT", tmp_path)

    pub_client = TestClient(ui_app.build_public_app())
    assert pub_client.get("/api/harness/status").status_code == 404
    assert pub_client.get("/api/harness/hooks").status_code == 404
    assert pub_client.get("/api/harness/checkpoints").status_code == 404
    assert pub_client.post("/api/harness/run/stream", json={"goal": "hi"}).status_code == 404
