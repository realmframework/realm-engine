"""Round-trip all portable stores and keep restored automation inactive."""

import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

from core.module_state import is_module_enabled
from core.routine_contracts import RoutineDefinition, RoutinesState
from core.social_contracts import SocialPost, SocialStudioState
from core.workflow_contracts import WorkflowDefinition, WorkflowState
from features.ui.backup_archive import AREA_SIDECAR_MODELS
from features.ui.test_backup import archive_bytes


def test_portable_module_stores_round_trip_through_the_backup_api(area_client: TestClient, tmp_path: Path) -> None:
    source = tmp_path / "knowledge_base"
    for name, model in AREA_SIDECAR_MODELS.items():
        (source / name).write_text(model().model_dump_json(), encoding="utf-8")
    rule = RoutineDefinition(
        id="weekday", name="Morning plan", prompt="Review the work board", allow_cloud=True,
        created_at="fixture", updated_at="fixture", last_slot_key="fixture",
    )
    social = SocialStudioState(posts=[SocialPost(id="draft", title="Saved idea", content="Synthetic draft.")])
    (source / "routines.json").write_text(RoutinesState(routines=[rule]).model_dump_json(), encoding="utf-8")
    (source / "social_studio.json").write_text(social.model_dump_json(), encoding="utf-8")
    download = area_client.get("/api/backup/export")
    assert download.status_code == 200
    with zipfile.ZipFile(io.BytesIO(download.content)) as archive:
        assert set(AREA_SIDECAR_MODELS) <= set(archive.namelist())

    assert area_client.post("/api/workspace/create", json={"name": "recovered", "template": "blank"}).status_code == 200
    files = {"file": ("backup.zip", download.content)}
    assert area_client.post("/api/backup/import", files=files).status_code == 200
    restored = tmp_path / "recovered"
    assert all((restored / name).is_file() for name in AREA_SIDECAR_MODELS)
    recovered = RoutinesState.model_validate_json((restored / "routines.json").read_bytes()).routines[0]
    assert recovered.prompt == rule.prompt
    assert not recovered.enabled and not recovered.allow_cloud and not recovered.catch_up_missed and not recovered.last_slot_key
    assert SocialStudioState.model_validate_json((restored / "social_studio.json").read_bytes()) == social
    assert area_client.post("/api/backup/import", files=files).status_code == 200


def test_conflicting_social_state_does_not_replace_an_existing_draft(area_client: TestClient, tmp_path: Path) -> None:
    local = SocialStudioState(posts=[SocialPost(id="draft", title="Local draft")])
    other = SocialStudioState(posts=[SocialPost(id="draft", title="From archive")])
    target = tmp_path / "knowledge_base"
    (target / "social_studio.json").write_text(local.model_dump_json(), encoding="utf-8")
    raw = archive_bytes({"guide.md": "# Synthetic guide", "social_studio.json": other.model_dump_json()})
    result = area_client.post("/api/backup/import", files={"file": ("backup.zip", raw)})
    assert result.status_code == 409
    assert not (target / "guide.md").exists()
    assert SocialStudioState.model_validate_json((target / "social_studio.json").read_bytes()) == local


def test_restore_does_not_activate_optional_studios_in_a_fresh_profile(area_client: TestClient, tmp_path: Path) -> None:
    workflow = WorkflowDefinition(id="imported", name="Review", trigger_kind="schedule", schedule_minutes=5,
                                  created_at="fixture", updated_at="fixture")
    raw = archive_bytes({"workflows.json": WorkflowState(workflows=[workflow]).model_dump_json()})
    assert area_client.post("/api/backup/import", files={"file": ("backup.zip", raw)}).status_code == 200
    assert not is_module_enabled(tmp_path, "workflows")
    restored = area_client.get("/api/workflows").json()["workflows"][0]
    assert restored["enabled"] is False and restored["catch_up_missed"] is False
    assert area_client.patch("/api/modules/workflows", json={"enabled": True}).status_code == 200
    assert is_module_enabled(tmp_path, "workflows")
