"""Comprehensive tests for self-contained Module Registry, legacy migration & safety guards."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.module_registry import READY_MODULE_IDS
from features.modules import router as modules_router
from features.modules import service


def _client(root: Path) -> TestClient:
    app = FastAPI()
    app.include_router(modules_router.build_router(lambda: root))
    return TestClient(app)


def test_fresh_workspace_defaults_to_lean_core(tmp_path: Path) -> None:
    client = _client(tmp_path)
    res = client.get("/api/modules")
    assert res.status_code == 200
    body = res.json()
    assert body["enabled_ids"] == []
    assert body["active_count"] == 0
    assert body["ready_ids"] == list(READY_MODULE_IDS)
    assert len(body["core"]) >= 5
    by_id = {m["id"]: m for m in body["modules"]}
    assert by_id["work_os"]["status"] == "ready" and by_id["work_os"]["enabled"] is False
    assert by_id["health_vitality"]["status"] == "ready" and by_id["health_vitality"]["privacy_default"] == "local_only"
    assert by_id["requirements_eng"]["status"] == "ready"
    assert by_id["seo_aeo_geo"]["status"] == "ready"
    assert by_id["programming"]["status"] == "ready"
    assert by_id["browser_pilot"]["status"] == "ready"
    assert by_id["channels_bridge"]["status"] == "ready"
    assert not (tmp_path / "modules.json").exists()


def test_legacy_upgrade_auto_enables_used_modules_without_data_loss(tmp_path: Path) -> None:
    cache = tmp_path / ".realm_cache"
    cache.mkdir()
    (cache / "knowledge_base.work_board.json").write_text('{"tasks": [{"id": "t1"}]}', encoding="utf-8")
    (tmp_path / "workflows.json").write_text('{"workflows": []}', encoding="utf-8")
    client = _client(tmp_path)
    body = client.get("/api/modules").json()
    assert set(body["enabled_ids"]) == {"work_os", "workflows"}
    assert "programming" not in body["enabled_ids"]
    assert "learning_craft" not in body["enabled_ids"]


def test_toggle_and_agent_binding_persists_without_deleting_user_data(tmp_path: Path) -> None:
    board_file = tmp_path / "work_board.json"
    board_file.write_text('{"tasks": [{"id": "keep-me"}]}', encoding="utf-8")
    client = _client(tmp_path)

    r1 = client.patch("/api/modules/work_os", json={"enabled": True, "bound_agent_id": "plague"})
    assert r1.status_code == 200
    by_id = {m["id"]: m for m in r1.json()["modules"]}
    assert by_id["work_os"]["enabled"] is True and by_id["work_os"]["bound_agent_id"] == "plague"
    assert service.is_module_enabled(tmp_path, "work_os") is True

    # Disabling hides controls only — user data & agent binding stay intact
    r2 = client.patch("/api/modules/work_os", json={"enabled": False})
    assert r2.status_code == 200
    by_id2 = {m["id"]: m for m in r2.json()["modules"]}
    assert by_id2["work_os"]["enabled"] is False and by_id2["work_os"]["bound_agent_id"] == "plague"
    assert board_file.read_text(encoding="utf-8") == '{"tasks": [{"id": "keep-me"}]}'
    assert service.is_module_enabled(tmp_path, "work_os") is False

    # Reset agent binding back to Auto
    r3 = client.patch("/api/modules/work_os", json={"bound_agent_id": "auto"})
    assert r3.status_code == 200
    assert {m["id"]: m for m in r3.json()["modules"]}["work_os"]["bound_agent_id"] == ""


def test_validation_blocks_unknown_coming_soon_and_invalid_agent_ids(tmp_path: Path, monkeypatch) -> None:
    from core.module_contracts import ModuleManifest
    from core.module_registry import MODULE_MAP
    monkeypatch.setitem(MODULE_MAP, "future_demo", ModuleManifest(id="future_demo", name="Future", category="growth", tagline="Soon", description="Future demo module", status="coming_soon"))
    client = _client(tmp_path)
    assert client.patch("/api/modules/nonexistent", json={"enabled": True}).status_code == 404
    assert client.patch("/api/modules/future_demo", json={"enabled": True}).status_code == 400
    assert client.patch("/api/modules/work_os", json={"bound_agent_id": "../evil"}).status_code == 400
    assert client.post("/api/modules/preset", json={"enabled_ids": ["nonexistent"]}).status_code == 404
    assert client.post("/api/modules/preset", json={"enabled_ids": ["future_demo"]}).status_code == 400


def test_preset_bulk_apply_preserves_bindings_and_recovers_corrupt_json(tmp_path: Path) -> None:
    client = _client(tmp_path)
    assert client.patch("/api/modules/programming", json={"bound_agent_id": "plague"}).status_code == 200

    all_res = client.post("/api/modules/preset", json={"enabled_ids": list(READY_MODULE_IDS)})
    assert all_res.status_code == 200
    assert set(all_res.json()["enabled_ids"]) == set(READY_MODULE_IDS)
    assert {m["id"]: m for m in all_res.json()["modules"]}["programming"]["bound_agent_id"] == "plague"

    core_res = client.post("/api/modules/preset", json={"enabled_ids": []})
    assert core_res.status_code == 200 and core_res.json()["enabled_ids"] == []
    assert {m["id"]: m for m in core_res.json()["modules"]}["programming"]["bound_agent_id"] == "plague"

    # Corrupt modules.json recovers safely to Lean Core without crashing
    (tmp_path / "modules.json").write_text("{corrupt-json", encoding="utf-8")
    rec = client.get("/api/modules")
    assert rec.status_code == 200 and rec.json()["enabled_ids"] == []


def test_symlinked_modules_json_is_rejected(tmp_path: Path) -> None:
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    data_dir = tmp_path / "vault"
    data_dir.mkdir()
    (data_dir / "modules.json").symlink_to(outside)
    client = _client(data_dir)
    assert client.get("/api/modules").status_code == 400
    assert client.patch("/api/modules/work_os", json={"enabled": True}).status_code == 400
