"""UI integration & public-mode isolation tests for Requirements Engineering Studio (Mage + Hunter)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_public_mode_never_exposes_requirements_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in (
        "/api/requirements",
        "/api/requirements/srs.md",
        "/api/requirements/acceptance.feature",
        "/api/requirements/traceability.csv",
    ):
        assert client.get(path).status_code == 404, f"Public mode leaked {path}"
    assert client.post("/api/requirements/items", json={"title": "Test", "statement": "The system shall test."}).status_code == 404
    assert client.post("/api/requirements/baselines", json={"label": "v1"}).status_code == 404


def test_local_ui_renders_requirements_studio_and_module_toggle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-req-btn"',
        'data-mod-gate="requirements_eng"',
        'id="req-modal"',
        'id="rq-tab-catalog"',
        'id="rq-tab-linter"',
        'id="rq-tab-trace"',
        'id="rq-tab-export"',
        'id="rq-trace-tbody"',
        "openRequirementsHub",
        "I18N_REQ",
    ):
        assert marker in html

    # Toggle requirements_eng module ON and verify local requirements API round-trip
    tog = client.patch("/api/modules/requirements_eng", json={"enabled": True})
    assert tog.status_code == 200
    assert any(m["id"] == "requirements_eng" and m["enabled"] for m in tog.json()["modules"])

    created = client.post("/api/requirements/items", json={
        "title": "Local-only persistence",
        "priority": "must",
        "statement": "The system shall persist requirements strictly on local disk.",
    })
    assert created.status_code == 200 and created.json()["item"]["id"] == "REQ-001"
    pushed = client.post("/api/requirements/items/REQ-001/push-task")
    assert pushed.status_code == 200 and pushed.json()["task_id"].startswith("tsk_")
