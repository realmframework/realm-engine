"""UI integration, public-mode isolation & Chat/Copilot skill prompt injection tests for Phase 4."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import agent_personas, skills_store
from core.agentic_contracts import SkillSpec
from features.ui import app as ui_app


def test_public_mode_never_exposes_forge_protocol_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    for path in ("/api/skills", "/api/mcp-hub", "/api/a2a", "/api/a2a/cards", "/.well-known/agent.json"):
        assert client.get(path).status_code == 404, f"Public mode leaked {path}"
    assert client.post("/api/a2a/delegate", json={"from_agent": "saga", "to_agent": "lisbeth", "task": "hi"}).status_code == 404


def test_local_ui_renders_forge_hub_and_mounts_protocol_routes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    client = TestClient(ui_app._build_local_app())

    html = client.get("/").text
    for marker in (
        'id="rail-forge-btn"',
        'data-mod-gate="ai_engineering"',
        'id="forge-modal"',
        'id="fg-tab-skills"',
        'id="fg-tab-mcp"',
        'id="fg-tab-a2a"',
        "openForgeHub",
        "I18N_FORGE",
    ):
        assert marker in html

    # Verify all 3 protocol routers & /.well-known/agent.json work cleanly in local mode
    assert client.get("/api/skills").status_code == 200
    assert client.get("/api/mcp-hub").status_code == 200
    assert client.get("/api/a2a").status_code == 200
    wk = client.get("/.well-known/agent.json")
    assert wk.status_code == 200 and wk.json()["protocolVersion"] == "0.2"


def test_active_persona_prompt_injects_triggered_skills_progressively(tmp_path: Path) -> None:
    skills_store.write_skill(
        tmp_path,
        SkillSpec(
            slug="architecture-review",
            name="Architecture Review",
            description="Review specs for modularity.",
            triggers=["architecture review"],
            realm_classes=["mage", "hunter"],
            body="# Protocol\nCheck coupling and security boundaries.",
        ),
    )
    # Idle query: compact <available_skills> index only (no full body)
    _, idle_prompt = agent_personas.active_persona_prompt(tmp_path, "lisbeth", area="knowledge_base", query="summarize notes")
    assert "<available_skills>" in idle_prompt and "architecture-review" in idle_prompt
    assert "Check coupling and security boundaries." not in idle_prompt

    # Matching query: full <active_skill> body loaded on demand!
    _, active_prompt = agent_personas.active_persona_prompt(tmp_path, "lisbeth", area="knowledge_base", query="Please do an architecture review")
    assert '<active_skill slug="architecture-review"' in active_prompt
    assert "Check coupling and security boundaries." in active_prompt
