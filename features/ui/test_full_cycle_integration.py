"""Holistic cross-module integration, workspace isolation, public-mode & legal notice tests."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core.file_types import is_ignored_relpath
from features.ui import app as ui_app


def _local_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    monkeypatch.setattr(ui_app.workspace, "REPO_ROOT", tmp_path)
    (tmp_path / "knowledge_base").mkdir(parents=True, exist_ok=True)
    (tmp_path / "knowledge_base" / "welcome.md").write_text("# Welcome\n\nSeed guide.\n", encoding="utf-8")
    return TestClient(ui_app._build_local_app())


def test_channels_captures_flow_live_into_health_and_work_board(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _local_client(tmp_path, monkeypatch)
    # 1. Channels health capture -> approve -> visible in /api/health
    cap_h = client.post("/api/channels/capture", json={"text": "78.2kg, 500ml water, 6k run 35min", "channel": "simulator"})
    assert cap_h.status_code == 200
    assert client.post(f"/api/channels/items/{cap_h.json()['item']['id']}/approve").status_code == 200
    hl = client.get("/api/health").json()
    assert hl["daily_logs"][0]["weight"] == 78.2
    assert hl["daily_logs"][0]["water_ml"] == 500
    assert hl["workouts"][0]["duration_min"] == 35

    # 2. Channels task capture -> approve -> visible in /api/work-board
    cap_t = client.post("/api/channels/capture", json={"text": "task: Final cycle sign-off due 2026-12-01 #high", "channel": "shortcut"})
    assert cap_t.status_code == 200
    assert client.post(f"/api/channels/items/{cap_t.json()['item']['id']}/approve").status_code == 200
    board = client.get("/api/work-board").json()
    assert any(t["title"] == "Final cycle sign-off" and t["priority"] == "high" for t in board["tasks"])


def test_requirements_to_programming_spec_handoff(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _local_client(tmp_path, monkeypatch)
    req = client.post("/api/requirements/items", json={"title": "Offline export", "statement": "System shall export JSON within 200ms.", "priority": "must"})
    assert req.status_code == 200
    req_id = req.json()["item"]["id"]
    hand = client.get(f"/api/programming/spec-handoff/{req_id}")
    assert hand.status_code == 200
    data = hand.json()
    assert req_id in data["checklist_md"] and "Offline export" in data["checklist_md"] and "test_req_" in data["test_stub_py"]


def test_internal_dirs_and_studio_json_never_leak_into_areas_or_backup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client = _local_client(tmp_path, monkeypatch)
    # Create internal system directories containing Markdown/JSON files
    for rel, txt in (
        ("memory/USER.md", "# User\n"),
        ("skills/demo/SKILL.md", "---\nname: Demo\n---\n"),
        ("modules/health_vitality/health.json", "{}"),
        ("ai_forge/a2a_state.json", "{}"),
        ("logs/realm-engine.log", "ok\n"),
        (".channels_secrets.json", '{"webhook_token":"rlm_secret"}'),
    ):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(txt, encoding="utf-8")
    # Create per-area studio JSON files inside knowledge_base
    for fname in ("requirements.json", "seo_studio.json", "programming.json", "browser_pilot.json"):
        (tmp_path / "knowledge_base" / fname).write_text("{}", encoding="utf-8")
        assert is_ignored_relpath(Path(fname))

    area_names = {a["name"] for a in client.get("/api/workspace").json()["areas"]}
    assert "knowledge_base" in area_names
    assert area_names.isdisjoint({"memory", "skills", "modules", "ai_forge", "logs"})

    # Backup ZIP must never leak secrets, health store, or internal studio JSON files
    exp = client.get("/api/backup/export", headers={"X-Knowledge-Area": "knowledge_base"})
    assert exp.status_code == 200
    with zipfile.ZipFile(io.BytesIO(exp.content)) as zf:
        names = set(zf.namelist())
    assert "welcome.md" in names
    assert names.isdisjoint({"requirements.json", "seo_studio.json", "programming.json", "browser_pilot.json", "secrets.json", ".channels_secrets.json", "health.json"})


def test_public_mode_unmounts_all_local_studio_surfaces(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in (
        "/api/modules", "/api/memory", "/api/skills", "/api/mcp-hub", "/api/a2a", "/api/a2a/peers",
        "/api/health", "/api/requirements", "/api/seo", "/api/programming", "/api/autonomy",
        "/api/browser", "/api/channels", "/api/terminal/sessions", "/api/backup/export",
    ):
        assert client.get(path).status_code == 404, f"Public mode exposed {path}"


def test_notice_legal_attribution_and_health_disclaimer_present(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    notice = " ".join((Path(__file__).resolve().parents[2] / "NOTICE").read_text(encoding="utf-8").split())
    assert "MIT License" in notice and "CC BY-SA 4.0" in notice and "not a regulated medical device" in notice
    client = _local_client(tmp_path, monkeypatch)
    html = client.get("/").text
    assert "Personal wellness log only (not medical advice)" in html
    assert "keine medizinische Beratung" in html
    assert "no es consejo médico" in html
    assert 'class="rail-main"' in html and 'class="rail-foot"' in html
