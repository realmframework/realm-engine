"""Exercise the local theme library and agent settings contract."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app
from features.ui import startup, workspace


@pytest.mark.parametrize(("saved_colors", "follow_agent"), [
    ({"theme_accent": "#49B5C7", "theme_glow": "#625134"}, False),
    ({"theme_accent": "#49B5C7"}, False),
    ({"theme_glow": "#625134"}, False),
    ({"theme_accent": "#4bb8e8", "theme_glow": "#6366f1"}, True),
    ({"theme_accent": "#49B5C7", "sync_agent_palette": True}, True),
    ({"sync_agent_palette": False}, False),
])
def test_startup_preserves_legacy_theme_colors(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    saved_colors: dict[str, str | bool], follow_agent: bool,
) -> None:
    profile = tmp_path / "workspace.json"
    profile.write_text(json.dumps(saved_colors), encoding="utf-8")
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", startup.load_local_config())

    config = area_client.get("/api/workspace").json()["config"]
    assert config["sync_agent_palette"] is follow_agent
    assert all(config[key] == value for key, value in saved_colors.items())


def test_theme_library_create_select_edit_and_delete(area_client: TestClient, tmp_path: Path) -> None:
    path = "/api/workspace/themes"
    appearance = "/api/workspace/appearance"
    colors = {"name": "Night Shift", "accent": "#b2ccdf", "glow": "#812542"}
    assert area_client.post(path, json={**colors, "accent": "url(https://example.org/)"}).status_code == 422
    assert area_client.post(path, json={**colors, "name": "REALM"}).status_code == 409
    assert area_client.post(path, json={**colors, "name": "Custom"}).status_code == 409
    assert area_client.post(path, json={**colors, "surface_effect": "eclipse"}).status_code == 422
    assert area_client.patch(path + "/millennium", json=colors).status_code == 404
    assert area_client.delete(path + "/millennium").status_code == 404
    response = area_client.post(path, json=colors)
    assert response.status_code == 200
    saved = response.json()["theme"]
    theme_id = saved["id"]
    assert theme_id == "night_shift" and not saved["is_built_in"]
    assert saved["atmosphere_effect"] == "supernova" and saved["surface_effect"] == "stitch_dots"
    assert saved["accent"] == "#B2CCDF" and saved["glow"] == colors["glow"]
    assert area_client.post(path, json=colors).status_code == 409
    assert area_client.post(appearance, json={"theme_selection": "unavailable"}).status_code == 400

    selected = area_client.post(appearance, json={"theme_selection": theme_id, "sync_agent_palette": False}).json()["config"]
    assert selected["theme_selection"] == theme_id and selected["theme_accent"] == "#B2CCDF"
    named = path + "/" + theme_id
    assert area_client.delete(named).status_code == 409
    updated = area_client.patch(named, json={**colors, "accent": "#C8D9E5", "atmosphere_effect": "eclipse", "surface_effect": "none"})
    assert updated.status_code == 200
    assert area_client.patch(named, json={**colors, "accent": "#C8D9E5"}).json()["theme"]["surface_effect"] == "none"
    reloaded = workspace.load_workspace_config(tmp_path / "workspace.json")
    assert reloaded.custom_themes[0].id == theme_id and reloaded.theme_accent == "#C8D9E5"

    # Temporarily following a class theme retains the manual choice for later.
    agent = {"name": "Reviewer", "realm_class": "mage", "palette": theme_id, "follow_class_theme": True}
    response = area_client.post("/api/agents", json=agent)
    assert response.status_code == 200 and response.json()["agent"]["follow_class_theme"]
    assert "follow_class_theme: true" in response.json()["agent"]["raw_markdown"]
    assert area_client.post(appearance, json={"theme_selection": "realm"}).status_code == 200
    assert area_client.delete(named).status_code == 409
    updated = area_client.post("/api/agents", json={**agent, "id": "reviewer", "palette": "realm", "follow_class_theme": False})
    assert updated.status_code == 200 and not updated.json()["agent"]["follow_class_theme"]
    assert area_client.delete(named).status_code == 200
    assert workspace.load_workspace_config(tmp_path / "workspace.json").custom_themes == []


def test_saved_palette_library_survives_settings_reset(area_client: TestClient) -> None:
    colors = {"name": "Nordic", "accent": "#90AAC2", "glow": "#9B3647"}
    created = area_client.post("/api/workspace/themes", json=colors)
    assert created.status_code == 200
    reset = area_client.post("/api/workspace/reset-defaults").json()["config"]
    assert reset["theme_selection"] == "" and reset["custom_themes"][0]["name"] == "Nordic"


def test_theme_alias_and_layer_choices_survive_reload(area_client: TestClient, tmp_path: Path) -> None:
    appearance = "/api/workspace/appearance"
    assert area_client.post(appearance, json={"atmosphere_override": "embers"}).status_code == 422
    response = area_client.post(appearance, json={
        "theme_selection": "custom", "atmosphere_override": "none", "surface_override": "ripples",
    })
    assert response.status_code == 200
    cfg = workspace.load_workspace_config(tmp_path / "workspace.json")
    assert (cfg.theme_selection, cfg.theme_accent, cfg.theme_glow) == ("millennium", "#CBD5E1", "#E11D48")
    assert (cfg.ambient_effects, cfg.atmosphere_override, cfg.surface_override) == (True, "none", "ripples")
    assert area_client.post(appearance, json={"surface_override": ""}).json()["config"]["surface_override"] == ""
