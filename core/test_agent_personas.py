"""Unit tests for file-first persona.md Agent Team presets, codec, and safety boundaries."""

from pathlib import Path

import pytest

from core import agent_personas
from core.persona_codec import build_persona_prompt, parse_persona_md, render_persona_md


def test_default_team_seeds_eight_persona_md_files(tmp_path: Path) -> None:
    agents = agent_personas.list_agents(tmp_path)
    ids = [a.id for a in agents]
    assert ids == ["saga", "lisbeth", "blomkvist", "plague", "milton", "erika", "annika", "palmgren"]
    for agent in agents:
        pfile = tmp_path / "agents" / agent.id / "persona.md"
        assert pfile.is_file()
        raw = pfile.read_text(encoding="utf-8")
        assert f"id: {agent.id}" in raw and "## Analytical Lens" in raw
        reparsed = parse_persona_md(raw, agent.id, str(pfile))
        assert reparsed is not None and reparsed.name == agent.name and not reparsed.customized


def test_custom_agent_edit_raw_markdown_delete_and_restore(tmp_path: Path) -> None:
    created = agent_personas.save_agent(
        tmp_path,
        name="IREB Examiner",
        role="Requirements Reviewer",
        tagline="Tests EARS syntax and testable acceptance criteria.",
        palette="dragon",
        default_format="ireb_srs",
        temperature=0.15,
        instructions="## Analytical Lens\nCheck every requirement for ambiguity and testability.",
    )
    assert created.id == "ireb_examiner" and not created.builtin
    assert (tmp_path / "agents" / "ireb_examiner" / "persona.md").is_file()

    # Customize a built-in agent via raw persona.md
    lisbeth = agent_personas.get_agent(tmp_path, "lisbeth")
    edited_md = render_persona_md(lisbeth).replace("Forensic Analyst", "Lead Forensic Investigator")
    updated = agent_personas.save_agent(tmp_path, agent_id="lisbeth", raw_markdown=edited_md)
    assert updated.role == "Lead Forensic Investigator" and updated.customized is True

    # Reset restores original built-in persona.md
    reset = agent_personas.reset_agent(tmp_path, "lisbeth")
    assert reset.role == "Forensic Analyst" and reset.customized is False

    # Deleting a built-in keeps it removed until explicit Restore Default Team
    assert agent_personas.delete_agent(tmp_path, "blomkvist") is True
    assert "blomkvist" not in {a.id for a in agent_personas.list_agents(tmp_path)}
    restored = agent_personas.restore_default_team(tmp_path)
    restored_ids = {a.id for a in restored}
    assert "blomkvist" in restored_ids and "ireb_examiner" in restored_ids


def test_cannot_delete_last_agent_and_prompt_keeps_craft_guardrail(tmp_path: Path) -> None:
    for aid in ("lisbeth", "blomkvist", "plague", "milton", "erika", "annika", "palmgren"):
        assert agent_personas.delete_agent(tmp_path, aid) is True
    with pytest.raises(ValueError, match="at least one"):
        agent_personas.delete_agent(tmp_path, "saga")

    agent, prompt = agent_personas.active_persona_prompt(tmp_path, "saga")
    assert agent.id == "saga"
    assert "[ACTIVE AGENT PERSONA: Saga" in prompt
    assert "You are Saga, the Lead Knowledge Agent inside REALM Engine." in prompt
    assert "Never introduce yourself as Kimi" in prompt
    assert "never break into fictional cosplay" in prompt
    assert build_persona_prompt(None) == ""


def test_realm_classes_catalog_and_legacy_persona_backwards_compat(tmp_path: Path) -> None:
    from core.realm_classes import REALM_CLASSES

    assert [c.id for c in REALM_CLASSES] == ["warrior", "mage", "hunter", "cleric", "bard"]
    for spec in REALM_CLASSES:
        assert spec.what and spec.why and spec.best_for and spec.prompt_directive and "## Analytical Lens" in spec.starter_instructions

    team = agent_personas.list_agents(tmp_path)
    assert {a.realm_class for a in team} == {"warrior", "mage", "cleric", "hunter", "bard"}

    # Legacy persona.md on disk WITHOUT a realm_class line inherits built-in class without false customized flag
    plague = agent_personas.get_agent(tmp_path, "plague")
    legacy_md = "\n".join(ln for ln in render_persona_md(plague).splitlines() if not ln.startswith("realm_class:")) + "\n"
    parsed_legacy = parse_persona_md(legacy_md, "plague")
    assert parsed_legacy is not None and parsed_legacy.realm_class == "warrior" and parsed_legacy.customized is False

    # Custom Cleric agent persists realm_class and injects archetype directive into system prompt
    healer = agent_personas.save_agent(tmp_path, name="Vitality Coach", role="Health Steward", realm_class="cleric", instructions="## Analytical Lens\nTrack sleep and sport.")
    assert healer.realm_class == "cleric"
    assert "realm_class: cleric" in (tmp_path / "agents" / "vitality_coach" / "persona.md").read_text(encoding="utf-8")
    _, h_prompt = agent_personas.active_persona_prompt(tmp_path, "vitality_coach")
    assert "REALM Class: Cleric (" in h_prompt and "never break into fictional cosplay" in h_prompt

    # Explicitly clearing a built-in agent's class marks customized=True, and reset restores default class
    cleared_md = render_persona_md(plague).replace("realm_class: warrior", "realm_class: ")
    cleared = agent_personas.save_agent(tmp_path, agent_id="plague", raw_markdown=cleared_md)
    assert cleared.realm_class == "" and cleared.customized is True
    assert agent_personas.reset_agent(tmp_path, "plague").realm_class == "warrior"
