"""UI integration & public-mode isolation tests for Programming Studio & REALM v2.0 Autonomy."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_public_mode_never_exposes_programming_or_autonomy_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in ("/api/autonomy", "/api/programming", "/api/programming/spec-handoff/REQ-001"):
        assert client.get(path).status_code == 404, f"Public mode leaked {path}"
    assert client.post("/api/autonomy/patch", json={"new_ceiling": "review_all"}).status_code == 404
    assert client.post("/api/programming/run", json={"preset_id": "env_check"}).status_code == 404
    assert client.post("/api/programming/commit", json={"message": "nope"}).status_code == 404


def test_local_ui_renders_programming_studio_autonomy_and_v2_classes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-prog-btn"',
        'data-mod-gate="programming"',
        'id="sh-pop-autonomy-btn"',
        'id="prog-modal"',
        'id="pr-tab-git"',
        'id="pr-tab-runner"',
        'id="pr-tab-decisions"',
        'id="pr-tab-specs"',
        'id="pr-tab-autonomy"',
        "openProgrammingHub",
        "I18N_PROG",
    ):
        assert marker in html

    # Authentic REALM v2.0 Classes exposed via /api/agents
    classes = {c["id"]: c for c in client.get("/api/agents").json()["realm_classes"]}
    assert "disagreement" in classes["mage"]["why"].lower()
    assert "stale" in classes["cleric"]["why"].lower()
    assert classes["warrior"]["owes_back"] and classes["hunter"]["symbol"] == "crosshair"

    # Toggle programming module ON and verify /api/autonomy + /api/programming round-trip
    tog = client.patch("/api/modules/programming", json={"enabled": True})
    assert tog.status_code == 200
    assert any(m["id"] == "programming" and m["enabled"] for m in tog.json()["modules"])
    assert client.get("/api/autonomy").json()["workspace_ceiling"] == "tier_1_2"
    assert client.get("/api/programming").status_code == 200
