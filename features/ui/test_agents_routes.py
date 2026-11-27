"""Integration tests for Agent Team API, persona.md CRUD, and mid-chat agent switching."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from features.ui import app as ui_app


def test_agent_team_api_crud_and_ui_shell(area_client: TestClient, tmp_path: Path) -> None:
    listed = area_client.get("/api/agents")
    assert listed.status_code == 200
    body = listed.json()
    assert body["active_agent"] == "saga" and body["sync_agent_palette"] is True
    ids = [a["id"] for a in body["agents"]]
    assert ids == ["saga", "lisbeth", "salander", "wasp", "mikael", "erika"]
    assert "raw_markdown" in body["agents"][0] and "## Signature Moves" in body["agents"][0]["raw_markdown"]

    # Select Lisbeth & toggle palette sync off
    sel = area_client.post("/api/agents/select", json={"agent_id": "lisbeth", "sync_agent_palette": False})
    assert sel.status_code == 200 and sel.json()["active_agent"] == "lisbeth" and sel.json()["sync_agent_palette"] is False

    # Create a custom agent
    created = area_client.post(
        "/api/agents",
        json={"name": "Startup CFO", "role": "Finance Advisor", "tagline": "Unit economics & burn rate.", "palette": "wasp", "temperature": 0.15, "instructions": "## Analytical Lens\nFocus on margin and runway."},
    )
    assert created.status_code == 200 and created.json()["agent"]["id"] == "startup_cfo"
    assert (tmp_path / "agents" / "startup_cfo" / "persona.md").is_file()

    # Starter agents are protected and custom agents are removable.
    assert area_client.delete("/api/agents/erika").status_code == 400
    assert area_client.get("/api/agents").json()["has_missing_defaults"] is False
    assert area_client.post("/api/agents/restore-defaults").json()["has_missing_defaults"] is False
    assert area_client.delete("/api/agents/startup_cfo").json()["deleted"] is True

    # UI exposes Agent Studio controls & single-source Fixed Global Theme switch (no duplicate toggle in Agents)
    html = area_client.get("/").text
    for marker in ('id="sidebar-agents-btn"', 'id="sidebar-formats-btn"', 'id="agent-studio-modal"', 'id="theme-fixed-toggle"', 'id="onboarding-fixed-theme-toggle"', "Your Agents", "exportMenuHtml", "persona.md", "openAgentStudio"):
        assert marker in html
    assert 'id="agent-sync-palette-toggle"' not in html
    assert 'id="onboarding-sync-agent-palette"' not in html
    assert "Team Roster" not in html
    assert 'id="sidebar-agent-badge"' not in html
    assert 'id="sidebar-format-badge"' not in html


def test_retired_active_starter_is_replaced_in_upgrade_roster(
    area_client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    profile = tmp_path / "agents" / "blomkvist" / "persona.md"
    profile.parent.mkdir(parents=True)
    profile.write_text("---\nid: blomkvist\nname: Blomkvist\n---\nUser changed the tester persona.\n", encoding="utf-8")
    monkeypatch.setattr(ui_app, "WORKSPACE_CONFIG", ui_app.WORKSPACE_CONFIG.model_copy(update={"active_agent": "blomkvist"}))
    team = area_client.get("/api/agents").json()
    assert team["active_agent"] == "mikael"
    assert [agent["id"] for agent in team["agents"]] == ["saga", "lisbeth", "salander", "wasp", "mikael", "erika"]
    assert area_client.post("/api/agents/restore-defaults").json()["agents"] == team["agents"]


def test_mid_chat_agent_switching_stamps_turns_and_injects_persona(
    area_client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen_personas: list[str] = []

    async def fake_stream_tutor(*_args: object, free_chat: bool = False, persona_instruction: str = "", **_kwargs: object) -> AsyncIterator[dict[str, object]]:
        assert free_chat is True
        seen_personas.append(persona_instruction)
        yield {"type": "token", "delta": "Structured response."}
        yield {"type": "meta", "provider": "ollama", "model": "qwen3:8b", "prompt_tokens": 140, "completion_tokens": 12, "thinking_tokens": 0, "duration_ms": 80, "tokens_per_sec": 150.0}

    monkeypatch.setattr(ui_app, "stream_tutor_events", fake_stream_tutor)
    fresh = TestClient(ui_app._build_local_app())

    r1 = fresh.post("/api/chats/team-chat-1/turn/stream", json={"query": "Draft spec", "free_chat": True, "ask_tutor": True, "agent_id": "saga"})
    assert r1.status_code == 200 and "event: done" in r1.text

    r2 = fresh.post("/api/chats/team-chat-1/turn/stream", json={"query": "Find threat vectors", "free_chat": True, "ask_tutor": True, "agent_id": "salander"})
    assert r2.status_code == 200 and "event: done" in r2.text

    assert "[ACTIVE AGENT PERSONA: Saga" in seen_personas[0]
    assert "[ACTIVE AGENT PERSONA: Salander" in seen_personas[1]

    session = fresh.get("/api/chats/team-chat-1?free_chat=true").json()
    assert session["last_agent_id"] == "salander"
    assert [(t["agent_id"], t["agent_name"]) for t in session["turns"]] == [("saga", "Saga"), ("salander", "Salander")]

    ctx = fresh.get("/api/chats/team-chat-1/context?free_chat=true").json()
    assert ctx["context_usage"]["persona_tokens"] > 0

    # Explicit mid-chat agent switch persists last_agent_id WITHOUT rewriting past turns' agent_name
    switched = fresh.post("/api/chats/team-chat-1/agent", json={"agent_id": "lisbeth", "free_chat": True})
    assert switched.status_code == 200 and switched.json()["last_agent_id"] == "lisbeth"
    after_switch = fresh.get("/api/chats/team-chat-1?free_chat=true").json()
    assert after_switch["last_agent_id"] == "lisbeth"
    assert [(t["agent_id"], t["agent_name"]) for t in after_switch["turns"]] == [("saga", "Saga"), ("salander", "Salander")]

    # Non-streaming /turn endpoint also stamps agent_id, agent_name and last_agent_id
    r_non_stream = fresh.post("/api/chats/vault-agent-chat/turn", json={"query": "hello", "ask_tutor": False, "agent_id": "wasp"})
    assert r_non_stream.status_code == 200
    ns_body = r_non_stream.json()
    assert ns_body["last_agent_id"] == "wasp"
    assert ns_body["turns"][0]["agent_id"] == "wasp" and ns_body["turns"][0]["agent_name"] == "Wasp"

    # Context endpoint honors explicit agent_id override and session last_agent_id
    ctx_override = fresh.get("/api/chats/team-chat-1/context?free_chat=true&agent_id=wasp").json()
    assert ctx_override["context_usage"]["persona_tokens"] > 0

    # Frontend never falls back to live activeAgentName() on finished historical turns
    html = fresh.get("/").text
    assert "escapeHtml(turnAuthorName(turn))" in html
    assert "turn.agent_name || activeAgentName()" not in html
    assert "resolveSessionAgentId" in html


def test_realm_classes_api_payload_crud_and_ui_markup(area_client: TestClient) -> None:
    body = area_client.get("/api/agents").json()
    assert [c["id"] for c in body["realm_classes"]] == ["warrior", "mage", "hunter", "cleric", "bard"]
    created = area_client.post(
        "/api/agents",
        json={"name": "Growth Bard", "role": "SEO Storyteller", "realm_class": "bard", "palette": "blomkvist", "temperature": 0.35, "instructions": "## Analytical Lens\nWrite clear GEO copy."},
    )
    assert created.status_code == 200
    ag = created.json()["agent"]
    assert ag["realm_class"] == "bard" and "realm_class: bard" in ag["raw_markdown"]
    # Invalid class normalizes safely to empty string
    bad = area_client.post("/api/agents", json={"name": "Neutral Bot", "role": "Helper", "realm_class": "paladin", "instructions": "Help cleanly."})
    assert bad.status_code == 200 and bad.json()["agent"]["realm_class"] == ""
    # Reclassifying an existing agent keeps her custom instructions intact, and cloning creates a distinct agent
    reclass = area_client.post("/api/agents", json={"id": ag["id"], "name": ag["name"], "role": ag["role"], "realm_class": "cleric", "mode": "summoned", "reach": True, "owes_back": "Daily Scroll", "instructions": ag["instructions"]})
    assert reclass.status_code == 200
    re_ag = reclass.json()["agent"]
    assert re_ag["id"] == ag["id"] and re_ag["realm_class"] == "cleric" and re_ag["mode"] == "summoned" and re_ag["reach"] is True and re_ag["owes_back"] == "Daily Scroll" and "Write clear GEO copy." in re_ag["instructions"]
    cloned = area_client.post("/api/agents", json={"name": "Growth Bard (Warrior)", "role": ag["role"], "realm_class": "warrior", "instructions": ag["instructions"]})
    assert cloned.status_code == 200 and cloned.json()["agent"]["id"] != ag["id"] and cloned.json()["agent"]["realm_class"] == "warrior"
    # Bespoke SVG icon identifiers only — zero Unicode dingbats in class metadata or UI chrome
    assert all(c["symbol"] not in {"⚔", "✦", "◎", "✧", "♪"} for c in body["realm_classes"])
    html = area_client.get("/").text
    for marker in ('id="agent-class-filter-bar"', 'id="agent-realm-guide"', 'id="agent-class-picker"', 'id="agent-class-detail"', 'id="agent-ed-mode"', 'id="agent-ed-reach"', 'id="agent-ed-owes"', "renderRealmClassPicker", "applyRealmClassDefaultsToEditor", "duplicateAgentToEditor", "turnAuthorClassBadgeHtml", "data-dup-agent"):
        assert marker in html
    for dingbat in ("⚔", "◎", "✧", "♪"):
        assert dingbat not in html
