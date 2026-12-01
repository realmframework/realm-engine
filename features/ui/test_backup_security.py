"""A restored archive cannot grant itself privileges."""

from pathlib import Path

from fastapi.testclient import TestClient

from features.ui.test_backup import archive_bytes


def test_restore_keeps_consent_and_imported_automation_inactive(area_client: TestClient, tmp_path: Path) -> None:
    from core.autonomy import AutonomyState
    from core.contracts import WorkspaceConfig
    from core.linked_vaults import cache_study_path
    from core.workflow_contracts import WorkflowDefinition, WorkflowState

    incoming = WorkspaceConfig(mobile_companion_enabled=True, trusted_rule_areas=["knowledge_base"])
    scheduled = WorkflowDefinition(
        id="scheduled_fixture", name="Imported calendar reminder", trigger_kind="schedule",
        schedule_minutes=5, created_at="fixture", updated_at="fixture",
    )
    archive = archive_bytes({
        "guide.md": "# Test blank guide",
        "AGENTS.md": "# Imported instructions",
        "workspace.json": incoming.model_dump_json(),
        "workflows.json": WorkflowState(workflows=[scheduled]).model_dump_json(),
        "realm_meta/autonomy.json": AutonomyState(workspace_ceiling="tier_1_3_patched").model_dump_json(),
        "realm_meta/agents/custom.md": "# Imported persona",
    })
    response = area_client.post("/api/backup/import", files={"file": ("backup.zip", archive, "application/zip")})
    assert response.status_code == 200
    assert response.json()["skipped_review_required"] == 3
    assert not response.json()["config"]["mobile_companion_enabled"]
    assert not response.json()["config"]["trusted_rule_areas"]
    assert (tmp_path / "knowledge_base" / "guide.md").is_file()
    assert not (tmp_path / "knowledge_base" / "AGENTS.md").exists()
    assert not (tmp_path / "agents" / "custom.md").exists()
    assert not (tmp_path / "autonomy.json").exists()
    workflows = WorkflowState.model_validate_json(cache_study_path("knowledge_base", "workflows.json", tmp_path).read_bytes())
    assert len(workflows.workflows) == 1 and workflows.workflows[0].name == scheduled.name
    assert not workflows.workflows[0].enabled and not workflows.workflows[0].catch_up_missed
