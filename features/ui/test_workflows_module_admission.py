"""Exercise the Hub's Workflows toggle at the scheduling and run boundaries."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from core.workflow_contracts import WorkflowDefinition
from features.ui import app as ui_app


@pytest.mark.asyncio
async def test_off_stops_new_workflow_runs_and_preserves_schedules(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    for suffix in ("first", "second"):
        created = area_client.post("/api/workflows", json={
            "name": suffix, "trigger_kind": "schedule", "schedule_minutes": 5,
        })
        assert created.status_code == 200
    workflows = area_client.get("/api/workflows").json()["workflows"]
    cfg = WorkspaceConfig()
    started: list[str] = []
    original = ui_app.workflow_engine.run_workflow_silent

    async def no_op(workflow: WorkflowDefinition, *_args: object, **_kwargs: object) -> None:
        started.append(str(workflow.name))
        assert area_client.patch("/api/modules/workflows", json={"enabled": False}).status_code == 200

    monkeypatch.setattr(ui_app.workflow_engine, "run_workflow_silent", no_op)
    assert area_client.patch("/api/modules/workflows", json={"enabled": False}).status_code == 200
    assert await ui_app.workflow_engine.tick_scheduled_workflows(cfg, {}, tmp_path) == 0
    run_path = f"/api/workflows/{workflows[0]['id']}/run/stream"
    assert area_client.post(run_path, json={"input_text": "test"}).status_code == 403
    assert not started

    assert area_client.patch("/api/modules/workflows", json={"enabled": True}).status_code == 200
    assert await ui_app.workflow_engine.tick_scheduled_workflows(cfg, {}, tmp_path) == 1
    assert len(started) == 1
    assert area_client.get("/api/workflows").json()["workflows"] == workflows
    assert await ui_app.workflow_engine.tick_scheduled_workflows(cfg, {}, tmp_path) == 0

    monkeypatch.setattr(ui_app.workflow_engine, "run_workflow_silent", original)
    assert area_client.patch("/api/modules/workflows", json={"enabled": True}).status_code == 200
    assert area_client.post(run_path, json={"input_text": "test"}).status_code == 200


@pytest.mark.asyncio
async def test_corrupt_module_preferences_fail_closed_without_copying_at_each_tick(
    area_client: TestClient, tmp_path: Path,
) -> None:
    assert area_client.post("/api/workflows", json={"name": "Saved schedule", "trigger_kind": "schedule", "schedule_minutes": 5}).status_code == 200
    (tmp_path / "modules.json").write_text("invalid", encoding="utf-8")

    for _ in range(2):
        assert await ui_app.workflow_engine.tick_scheduled_workflows(WorkspaceConfig(), {}, tmp_path) == 0
    assert not list(tmp_path.glob("modules.json.corrupt*"))

    recovered = area_client.patch("/api/modules/workflows", json={"enabled": True})
    assert recovered.status_code == 200 and "workflows" in recovered.json()["enabled_ids"]
    assert (tmp_path / "modules.json.corrupt").read_text(encoding="utf-8") == "invalid"
