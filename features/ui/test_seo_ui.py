"""UI integration & public-mode isolation tests for SEO, AEO & GEO Studio (Bard + Hunter)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_public_mode_never_exposes_seo_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in ("/api/seo", "/api/seo/llms.txt", "/api/seo/report.md", "/api/seo/robots-snippet"):
        assert client.get(path).status_code == 404, f"Public mode leaked {path}"
    assert client.post("/api/seo/analyze", json={"markdown_text": "# Hello"}).status_code == 404
    assert client.post("/api/seo/schema", json={"kind": "Article", "title": "Test"}).status_code == 404
    assert client.post("/api/seo/briefs", json={"title": "Test", "target_keyword": "test"}).status_code == 404


def test_local_ui_renders_seo_studio_and_module_toggle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-seo-btn"',
        'data-mod-gate="seo_aeo_geo"',
        'id="seo-modal"',
        'id="seo-tab-audit"',
        'id="seo-tab-briefs"',
        'id="seo-tab-schema"',
        'id="seo-tab-ai"',
        "openSeoHub",
        "openSeoWithRenderedDom",
        "I18N_SEO",
    ):
        assert marker in html

    tog = client.patch("/api/modules/seo_aeo_geo", json={"enabled": True})
    assert tog.status_code == 200
    assert any(m["id"] == "seo_aeo_geo" and m["enabled"] for m in tog.json()["modules"])

    aud = client.post("/api/seo/analyze", json={"markdown_text": "# Local AI Guide\n\n## How does it work?\n\nRuns 100% locally in 40ms.", "target_keyword": "local ai"})
    assert aud.status_code == 200 and aud.json()["audit"]["overall_score"] > 0
