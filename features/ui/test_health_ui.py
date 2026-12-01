"""UI integration, public-mode isolation & Cleric Heartbeat reminder tests for Health & Vitality."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_public_mode_never_exposes_health_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in ("/api/health", "/api/health/summary.md", "/api/health/calendar.ics", "/api/health/export.csv"):
        assert client.get(path).status_code == 404, f"Public mode leaked {path}"
    assert client.post("/api/health/quick", json={"water_delta_ml": 250}).status_code == 404
    assert client.post("/api/health/appointments", json={"title": "GP", "date": "2026-12-01"}).status_code == 404
    assert client.post("/api/health/import", files={"file": ("h.csv", b"date,weight\n2026-11-20,75\n", "text/csv")}).status_code == 404


def test_local_ui_renders_health_hub_and_cleric_heartbeat_respects_module_toggle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-health-btn"',
        'data-mod-gate="health_vitality"',
        'id="health-modal"',
        'id="hl-tab-today"',
        'id="hl-tab-sport"',
        'id="hl-tab-medical"',
        'id="hl-tab-calendar"',
        'id="hl-tab-settings"',
        'id="hl-cycle-box"',
        'id="hl-cal-grid"',
        "openHealthHub",
        "I18N_HEALTH",
    ):
        assert marker in html

    # Schedule an appointment tomorrow
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    assert client.post("/api/health/appointments", json={"title": "Annual Checkup", "date": tomorrow, "start_time": "09:30"}).status_code == 200

    # While health_vitality module is OFF (Lean Core), Heartbeat stays quiet about health appointments
    hb_off = client.post("/api/memory/heartbeat/run").json()
    assert not any(b["action_kind"] == "open_health" for b in hb_off["overview"]["briefings"])

    # Enable health_vitality -> Cleric Heartbeat surfaces quiet upcoming appointment briefing!
    assert client.patch("/api/modules/health_vitality", json={"enabled": True}).status_code == 200
    hb_on = client.post("/api/memory/heartbeat/run").json()
    assert any(b["action_kind"] == "open_health" and b["realm_class"] == "cleric" for b in hb_on["overview"]["briefings"])

    # Blueprint pack export NEVER leaks private health.json data!
    exp = client.post("/api/creator-packs/export", json={"name": "Safe Pack", "modules": ["health_vitality"]})
    assert exp.status_code == 200
    assert b"Annual Checkup" not in exp.content

    # Multipart /api/health/import passes full local http_guard + upload_body_guard middleware cleanly
    imp = client.post("/api/health/import", files={"file": ("daily.csv", b"date,weight_kg,water_ml\n2026-11-22,76.0,2100\n", "text/csv")})
    assert imp.status_code == 200 and imp.json()["imported_days"] == 1
