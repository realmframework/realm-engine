"""Verify approved agent restore, speech policy, and conflict-safe theme recovery."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from core.contracts import SavedTheme, WorkspaceConfig
from features.ui import app as ui_app
from features.ui import chat_store, workspace
from features.ui.test_backup import archive_bytes

_PERSONA = "realm_meta/agents/orchard_keeper.md"
_VOICES = "realm_meta/agent_voice.json"
_THEME = {
    "name": "Orchard Dusk", "accent": "#78C993", "glow": "#1C5541",
    "atmosphere_effect": "halo", "surface_effect": "ripples",
}
_LOCAL_VOICE = {"model": "phonon:latest", "voice": "Alfie"}
_INSTRUCTIONS = "Check only the orchard index."


def _restore(client: TestClient, raw: bytes, **fields: str) -> Response:
    return client.post("/api/backup/import", files={"file": ("backup.zip", raw)}, data=fields)


def _fresh_profile(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (root / "knowledge_base").mkdir(parents=True)
    monkeypatch.setattr(workspace, "REPO_ROOT", root)
    monkeypatch.setattr(workspace, "WORKSPACE_FILE", root / "workspace.json")
    monkeypatch.setattr(chat_store, "CHATS_FILE", root / "chats.json")
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", WorkspaceConfig())
    monkeypatch.setattr(ui_app, "INDEX", [])


def test_backup_round_trips_persona_theme_and_voices_after_review(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = area_client
    theme = client.post("/api/workspace/themes", json=_THEME).json()["theme"]
    config = client.get("/api/workspace").json()["config"]
    assert client.post("/api/workspace", json={**config, "theme_selection": theme["id"]}).status_code == 200
    agent = client.post("/api/agents", json={
        "name": "Orchard Keeper", "palette": theme["id"], "follow_class_theme": False,
        "instructions": _INSTRUCTIONS, "realm_class": "cleric",
    }).json()["agent"]
    assert client.post("/api/agents/select", json={"agent_id": agent["id"]}).status_code == 200
    for aid in (agent["id"], "lisbeth"):
        assert client.put(f"/api/agents/{aid}/speech", json=_LOCAL_VOICE).status_code == 200
    raw = client.get("/api/backup/export").content

    root = tmp_path / "fresh"
    _fresh_profile(root, monkeypatch)
    preview = _restore(client, raw, review_agents="1").json()["agent_review"]
    assert [a["name"] for a in preview["agents"]] == ["Orchard Keeper"]
    assert _INSTRUCTIONS in preview["agents"][0]["persona"]
    assert not (root / "knowledge_base/shared.md").exists()
    assert not (root / "agent_voice.json").exists()
    assert not (root / "agents/orchard_keeper/persona.md").exists()

    restored = _restore(client, raw, review_token=preview["token"])
    assert restored.status_code == 200
    result = restored.json()
    assert result["restored_agents"] == 1 and result["skipped_review_required"] == result["skipped_agent_voices"] == 0
    assert result["config"]["custom_themes"] == [theme] and result["config"]["theme_selection"] == theme["id"]
    team = client.get("/api/agents").json()
    assert team["active_agent"] == "saga" and team["speech_profiles"] == {"orchard_keeper": _LOCAL_VOICE, "lisbeth": _LOCAL_VOICE}
    saved = next(a for a in team["agents"] if a["id"] == agent["id"])
    assert saved["raw_markdown"] == agent["raw_markdown"] and saved["palette"] == theme["id"]
    assert _restore(client, raw, review_token=preview["token"]).status_code == 409
    repeated = _restore(client, raw, review_agents="1").json()
    assert repeated["restored_agents"] == repeated["skipped_review_required"] == repeated["skipped_agent_voices"] == 0


def test_persona_approval_is_bound_to_archive_and_destination(
    area_client: TestClient, tmp_path: Path,
) -> None:
    raw = archive_bytes({_PERSONA: "# Review this persona", "guide.md": "# Source"})
    token = _restore(area_client, raw, review_agents="1").json()["agent_review"]["token"]
    changed = archive_bytes({_PERSONA: "# Different persona", "guide.md": "# Source"})
    assert _restore(area_client, changed, review_token=token).status_code == 409
    token = _restore(area_client, raw, review_agents="1").json()["agent_review"]["token"]
    area_client.post("/api/workspace/create", json={"name": "other", "template": "blank"})
    assert _restore(area_client, raw, review_token=token).status_code == 409
    assert not (tmp_path / "agents/orchard_keeper/persona.md").exists()
    assert not (tmp_path / "other/guide.md").exists()


def test_restore_leaves_unreviewed_persona_and_policy_denied_voice_in_zip(
    area_client: TestClient, tmp_path: Path,
) -> None:
    voices = {"orchard_keeper": _LOCAL_VOICE, "lisbeth": {"model": "openai:tts-1", "voice": "alloy"}}
    raw = archive_bytes({_PERSONA: "# Imported persona", _VOICES: json.dumps(voices)})
    response = _restore(area_client, raw)
    assert response.status_code == 200 and response.json()["skipped_agent_voices"] == 2
    assert response.json()["skipped_review_required"] == 1
    assert not (tmp_path / "agents/orchard_keeper/persona.md").exists()
    token = _restore(area_client, raw, review_agents="1").json()["agent_review"]["token"]
    result = _restore(area_client, raw, review_token=token).json()
    assert result["config"]["strict_local_only"] is True and result["skipped_agent_voices"] == 1
    assert area_client.get("/api/agents").json()["speech_profiles"] == {"orchard_keeper": _LOCAL_VOICE}


def test_backup_theme_conflict_keeps_both_the_original_theme_and_guides(area_client: TestClient, tmp_path: Path) -> None:
    theme = area_client.post("/api/workspace/themes", json=_THEME).json()["theme"]
    config = WorkspaceConfig(custom_themes=[SavedTheme.model_validate({**theme, "accent": "#000000"})])
    raw = archive_bytes({"guide.md": "# Incoming", "workspace.json": config.model_dump_json()})
    assert _restore(area_client, raw).status_code == 409
    assert not (tmp_path / "knowledge_base/guide.md").exists()
    assert area_client.get("/api/workspace").json()["config"]["custom_themes"] == [theme]


def test_restore_rolls_back_new_agent_and_voice_when_activation_fails(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    raw = archive_bytes({_PERSONA: "# Imported persona", _VOICES: json.dumps({"orchard_keeper": _LOCAL_VOICE})})
    token = _restore(area_client, raw, review_agents="1").json()["agent_review"]["token"]
    ingest = ui_app.ingest_directory

    def fail_once(*_args: object, **_kwargs: object):
        monkeypatch.setattr(ui_app, "ingest_directory", ingest)
        raise OSError("Synthetic indexing failure")

    monkeypatch.setattr(ui_app, "ingest_directory", fail_once)
    assert _restore(area_client, raw, review_token=token).status_code == 400
    assert not (tmp_path / "agents/orchard_keeper/persona.md").exists()
    assert not (tmp_path / "agent_voice.json").exists()
