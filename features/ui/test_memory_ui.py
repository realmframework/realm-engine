"""UI integration, public-mode isolation, and Chat/Copilot prompt injection tests for Living Memory."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from core import agent_personas, living_memory
from features.ui import app as ui_app


def test_public_mode_never_exposes_memory_endpoints(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("REALM_MODE", "public")
    client = TestClient(ui_app.build_public_app())
    assert client.get("/api/memory").status_code == 404
    assert client.put("/api/memory/user", json={"content": "x"}).status_code == 404
    assert client.post("/api/memory/heartbeat/run").status_code == 404
    assert client.post("/api/memory/curate").status_code == 404


def test_local_ui_renders_memory_hub_and_wires_api(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REALM_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("REALM_MODE", raising=False)
    app = ui_app._build_local_app()
    client = TestClient(app)

    html = client.get("/").text
    for marker in (
        'id="rail-memory-btn"',
        'id="rail-briefing-count"',
        'id="memory-modal"',
        'id="mem-tab-briefings"',
        'id="mem-tab-proposals"',
        'id="mem-tab-docs"',
        'id="mem-tab-daily"',
        'id="mem-inject-toggle"',
        "openMemoryHub",
        "loadMemoryOverview",
        "I18N_MEMORY",
    ):
        assert marker in html

    # Verify mounted local /api/memory routes work end-to-end
    res = client.put("/api/memory/user", json={"content": "# User\n- Direct answers."})
    assert res.status_code == 200 and "Direct answers." in res.json()["user_md"]
    hb = client.post("/api/memory/heartbeat/run")
    assert hb.status_code == 200 and hb.json()["ran"] is True


def test_active_persona_prompt_injects_living_memory_per_area(tmp_path: Path) -> None:
    # Default empty memory adds zero tokens to persona prompt
    _, base_prompt = agent_personas.active_persona_prompt(tmp_path, "saga", area="knowledge_base")
    assert "<user_profile_memory>" not in base_prompt
    assert "<workspace_memory" not in base_prompt

    # Populate global USER.md + area-specific MEMORY.md for two distinct areas
    living_memory.write_md_safe(living_memory.user_memory_path(tmp_path), "- Role: Solopreneur founder")
    living_memory.write_md_safe(living_memory.workspace_memory_path(tmp_path, "knowledge_base"), "- Stack: FastAPI + Vanilla JS")
    living_memory.write_md_safe(living_memory.workspace_memory_path(tmp_path, "health_lab"), "- Goal: 8h sleep")

    _, kb_prompt = agent_personas.active_persona_prompt(tmp_path, "saga", area="knowledge_base")
    assert "Role: Solopreneur founder" in kb_prompt
    assert "Stack: FastAPI + Vanilla JS" in kb_prompt
    assert "Goal: 8h sleep" not in kb_prompt

    _, hl_prompt = agent_personas.active_persona_prompt(tmp_path, "saga", area="health_lab")
    assert "Role: Solopreneur founder" in hl_prompt
    assert "Goal: 8h sleep" in hl_prompt
    assert "Stack: FastAPI + Vanilla JS" not in hl_prompt

    # Turning inject_into_prompts off removes memory cleanly from Chat/Copilot prompts
    state = living_memory.load_memory_state(tmp_path)
    state.config = state.config.model_copy(update={"inject_into_prompts": False})
    living_memory.save_memory_state(tmp_path, state)
    _, muted_prompt = agent_personas.active_persona_prompt(tmp_path, "saga", area="knowledge_base")
    assert "Role: Solopreneur founder" not in muted_prompt
    assert "Stack: FastAPI + Vanilla JS" not in muted_prompt
