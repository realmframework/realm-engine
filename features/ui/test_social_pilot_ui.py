"""UI integration, backup, registry & public-mode isolation tests for Web Pilot, Creator MCP & Social Studio."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import file_types, module_registry
from features.ui import app as ui_app
from features.ui import backup_meta


def test_public_mode_never_exposes_social_or_pilot_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    assert client.get("/api/social").status_code == 404
    assert client.post("/api/social/atomize", json={"source_text": "test"}).status_code == 404
    assert client.post("/api/browser/pilot/step", json={"goal": "test"}).status_code == 404
    assert client.get("/api/mcp-hub/presets").status_code == 404
    assert client.get("/api/finance").status_code == 404
    assert client.get("/companion").status_code == 404
    assert client.get("/api/companion/status").status_code == 404


def test_social_studio_registry_backup_and_local_ui_markers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert "social_studio" in module_registry.READY_MODULE_IDS and "finance_studio" in module_registry.READY_MODULE_IDS
    assert len(module_registry.READY_MODULE_IDS) == 12
    assert "social_studio.json" in file_types.REALM_INTERNAL_ROOT_FILES
    assert "finance.json" in file_types.REALM_INTERNAL_ROOT_FILES
    assert "social_studio.json" in backup_meta.AREA_SIDECAR_NAMES

    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-social-btn"',
        'data-mod-gate="social_studio"',
        'id="social-modal"',
        'id="soc-atomize-form"',
        'id="soc-exp-pdf-btn"',
        'id="soc-exp-reel-btn"',
        'id="fg-mcp-creator-presets"',
        'id="rail-finance-btn"',
        'data-mod-gate="finance_studio"',
        'id="finance-modal"',
        'id="cfg-companion-toggle"',
        'id="stt-engine-badge"',
        "openSocialStudio",
        "openFinanceStudio",
        "syncAgentBrowserPane",
        "syncNativeBrowserBounds",
        "renderForgeCreatorMcpPresets",
    ):
        assert marker in html
    assert 'id="bp-pilot-form"' not in html and 'id="bp-pilot-toggle-btn"' not in html

    mod = client.patch("/api/modules/social_studio", json={"enabled": True})
    assert mod.status_code == 200 and "social_studio" in mod.json()["enabled_ids"]
    ov = client.get("/api/social")
    assert ov.status_code == 200 and "brand_voice" in ov.json()
    assert client.get("/api/finance").status_code == 200
    assert client.get("/companion").status_code == 200
    assert client.get("/companion/manifest.webmanifest").status_code == 200
    assert client.get("/api/companion/status").status_code == 200
