"""Composition-root integration tests for Person Card API, Routines mount, Backups & Public Mode."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from core.person_contracts import PersonCardState
from features.ui import app as ui_app
from features.ui import backup_meta
from features.ui.template import HTML_PAGE


def test_person_card_api_backup_stripping_and_public_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    kb = tmp_path / "knowledge_base"
    kb.mkdir()
    (kb / "notes.md").write_text("# Notes\nWeekly roadmap.\n", encoding="utf-8")
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    cfg = WorkspaceConfig(knowledge_dir="knowledge_base", active_dirs=["knowledge_base"], strict_local_only=True)
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", cfg)
    client = TestClient(ui_app._build_local_app(), base_url="http://127.0.0.1:8000")

    put = client.put("/api/memory/person-card", json={
        "display_name": "Alex", "preferred_languages": "EN, DE", "timezone_label": "Europe/Berlin",
        "facets": [
            {"id": "core", "title": "Core", "kind": "core", "content": "Be brief.", "visibility": "all", "allowed_classes": [], "allowed_agent_ids": [], "local_only": False, "enabled": True},
            {"id": "health", "title": "Health", "kind": "health", "content": "Run 5k Mondays.", "visibility": "selected", "allowed_classes": ["cleric"], "allowed_agent_ids": [], "local_only": True, "enabled": True},
        ],
    })
    assert put.status_code == 200 and put.json()["card"]["display_name"] == "Alex"

    # Cleric sees Health locally, strictly withheld in Cloud preview!
    loc = client.get("/api/memory/person-card/preview?agent_id=erika&local=true").json()
    cld = client.get("/api/memory/person-card/preview?agent_id=erika&local=false").json()
    assert "Health" in loc["visible"] and "Run 5k" in loc["prompt_preview"]
    assert "Health" in cld["withheld"] and "Run 5k" not in cld["prompt_preview"]

    # Workspace backup strips local_only Health content & includes routines.json sidecar
    meta = backup_meta.collect_portable_meta(tmp_path, "knowledge_base")
    assert "realm_meta/memory/person_card.json" in meta
    backed = PersonCardState.model_validate_json(meta["realm_meta/memory/person_card.json"].decode("utf-8"))
    by_id = {f.id: f.content for f in backed.facets}
    assert by_id["core"] == "Be brief." and by_id["health"] == ""
    assert "routines.json" in backup_meta.AREA_SIDECAR_NAMES

    # Routines endpoint mounted in local mode, both unmounted (404) in public mode
    assert client.get("/api/routines").status_code == 200
    pub = TestClient(ui_app.build_public_app(data_dir=tmp_path))
    assert pub.get("/api/routines").status_code == 404
    assert pub.get("/api/memory/person-card").status_code == 404

    # UI markers rendered cleanly
    for marker in ('id="mem-tab-routines"', 'id="mem-tab-person"', 'id="agent-ed-person-row"', 'id="wf-sched-kind"'):
        assert marker in HTML_PAGE
