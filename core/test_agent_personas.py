"""Unit tests for file-first persona.md Agent Team presets, codec, and safety boundaries."""

from hashlib import sha256
from pathlib import Path

import pytest

from core import agent_personas, agent_upgrade
from core.persona_codec import build_persona_prompt, parse_persona_md, render_persona_md


def test_default_team_seeds_six_persona_md_files(tmp_path: Path) -> None:
    agents = agent_personas.list_agents(tmp_path)
    ids = [a.id for a in agents]
    assert ids == ["saga", "lisbeth", "salander", "wasp", "mikael", "erika"]
    assert [(a.realm_class, a.palette, a.follow_class_theme) for a in agents] == [
        ("", "realm", True), ("mage", "mage", True), ("warrior", "warrior", True),
        ("hunter", "hunter", True), ("bard", "bard", True), ("cleric", "cleric", True),
    ]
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
    edited_md = render_persona_md(lisbeth).replace("Strategy & Systems Mage", "Lead Forensic Investigator")
    updated = agent_personas.save_agent(tmp_path, agent_id="lisbeth", raw_markdown=edited_md)
    assert updated.role == "Lead Forensic Investigator" and updated.customized is True

    # Reset restores original built-in persona.md
    reset = agent_personas.reset_agent(tmp_path, "lisbeth")
    assert reset.role == "Strategy & Systems Mage" and reset.customized is False

    assert agent_personas.delete_agent(tmp_path, "ireb_examiner")
    assert {a.id for a in agent_personas.restore_default_team(tmp_path)} == {
        "saga", "lisbeth", "salander", "wasp", "mikael", "erika",
    }


def test_starter_agents_cannot_be_deleted_or_replaced_by_a_new_agent(tmp_path: Path) -> None:
    for aid in ("saga", "lisbeth", "salander", "wasp", "mikael", "erika"):
        with pytest.raises(ValueError, match="Starter agents"):
            agent_personas.delete_agent(tmp_path, aid)
    with pytest.raises(ValueError, match="already exists"):
        agent_personas.save_agent(tmp_path, name="Saga")
    copied = agent_personas.save_agent(tmp_path, name="Saga copy")
    assert not copied.builtin and copied.id == "saga_copy"
    with pytest.raises(ValueError, match="keeps its ID"):
        agent_personas.save_agent(tmp_path, agent_id="saga_copy", raw_markdown="---\nid: saga\nname: Test\n---\n")
    assert agent_personas.get_agent(tmp_path, "saga").name == "Saga"


def test_classless_saga_prompt_keeps_craft_guardrail(tmp_path: Path) -> None:
    agent, prompt = agent_personas.active_persona_prompt(tmp_path, "saga")
    assert agent.id == "saga"
    assert "[ACTIVE AGENT PERSONA: Saga" in prompt
    assert "You are Saga, the Lead Everyday Companion inside REALM Engine." in prompt
    assert "Never guess its identity or invent a disclosure policy" in prompt
    assert "never break into fictional cosplay" in prompt
    assert build_persona_prompt(None) == ""


def test_realm_classes_catalog_and_legacy_persona_backwards_compat(tmp_path: Path) -> None:
    from core.realm_classes import REALM_CLASSES

    assert [c.id for c in REALM_CLASSES] == ["warrior", "mage", "hunter", "cleric", "bard"]
    for spec in REALM_CLASSES:
        assert spec.what and spec.why and spec.best_for and spec.prompt_directive and "## Analytical Lens" in spec.starter_instructions

    team = agent_personas.list_agents(tmp_path)
    assert {a.realm_class for a in team} == {"", "warrior", "mage", "cleric", "hunter", "bard"}

    # Legacy persona.md on disk WITHOUT a realm_class line inherits built-in class without false customized flag
    salander = agent_personas.get_agent(tmp_path, "salander")
    legacy_md = "\n".join(ln for ln in render_persona_md(salander).splitlines() if not ln.startswith("realm_class:")) + "\n"
    parsed_legacy = parse_persona_md(legacy_md, "salander")
    assert parsed_legacy is not None and parsed_legacy.realm_class == "warrior" and parsed_legacy.customized is False

    # Custom Cleric agent persists realm_class and injects archetype directive into system prompt
    healer = agent_personas.save_agent(tmp_path, name="Vitality Coach", role="Health Steward", realm_class="cleric", instructions="## Analytical Lens\nTrack sleep and sport.")
    assert healer.realm_class == "cleric"
    assert "realm_class: cleric" in (tmp_path / "agents" / "vitality_coach" / "persona.md").read_text(encoding="utf-8")
    _, h_prompt = agent_personas.active_persona_prompt(tmp_path, "vitality_coach")
    assert "REALM Class: Cleric (" in h_prompt and "never break into fictional cosplay" in h_prompt

    # Explicitly clearing a built-in agent's class marks customized=True, and reset restores default class
    cleared_md = render_persona_md(salander).replace("realm_class: warrior", "realm_class: ")
    cleared = agent_personas.save_agent(tmp_path, agent_id="salander", raw_markdown=cleared_md)
    assert cleared.realm_class == "" and cleared.customized is True
    assert agent_personas.reset_agent(tmp_path, "salander").realm_class == "warrior"


def test_pre_release_upgrade_updates_only_the_unchanged_kept_starter(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    raw = "---\nid: saga\nname: Saga\nrealm_class: cleric\n---\nOld starter.\n"
    old_saga = tmp_path / "agents" / "saga" / "persona.md"
    old_saga.parent.mkdir(parents=True)
    old_saga.write_text(raw, encoding="utf-8")
    monkeypatch.setitem(agent_upgrade._FACTORY_DIGESTS, "saga", sha256(raw.encode()).hexdigest())
    assert agent_personas.get_agent(tmp_path, "saga").realm_class == ""
    old_saga.write_text(raw + "My custom instructions.\n", encoding="utf-8")
    upgraded = agent_personas.get_agent(tmp_path, "saga")
    assert upgraded.realm_class == "cleric" and "My custom instructions." in upgraded.instructions


def test_pre_release_upgrade_excludes_edited_retired_agents_by_id(tmp_path: Path) -> None:
    for aid in ("blomkvist", "plague", "milton", "annika", "palmgren"):
        old = tmp_path / "agents" / aid / "persona.md"
        old.parent.mkdir(parents=True)
        old.write_text(f"---\nid: {aid}\nname: Edited {aid}\n---\nLocal test edits.\n", encoding="utf-8")
    agent_personas.save_agent(tmp_path, name="My specialist")
    assert [a.id for a in agent_personas.list_agents(tmp_path)] == [
        "saga", "lisbeth", "salander", "wasp", "mikael", "erika", "my_specialist",
    ]
    assert agent_personas.get_agent(tmp_path, "blomkvist").id == "mikael"
    assert "Local test edits." in (tmp_path / "agents" / "blomkvist" / "persona.md").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="starter agent ID is retired"):
        agent_personas.save_agent(tmp_path, agent_id="blomkvist", name="A reimported starter")
