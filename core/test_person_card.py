"""Tests for Person Card storage (0600), per-agent visibility filtering & hard cloud privacy guard."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from core import agent_personas, person_card
from core.person_contracts import PersonCardState, PersonFacet


def test_default_person_card_causes_zero_prompt_pollution(tmp_path: Path) -> None:
    assert person_card.build_person_card_prompt_block(tmp_path, agent_id="saga", realm_class="cleric") == ""


def test_per_agent_visibility_and_hard_local_only_cloud_guard(tmp_path: Path) -> None:
    card = PersonCardState(
        display_name="Luis",
        preferred_languages="DE, EN, ES",
        facets=[
            PersonFacet(id="core", title="Core", kind="core", content="Prefer crisp direct replies.", visibility="all", local_only=False),
            PersonFacet(id="work", title="Work", kind="work", content="Principal Engineer building REALM.", visibility="selected", allowed_classes=["mage", "warrior", "hunter"], local_only=False),
            PersonFacet(id="health", title="Health", kind="health", content="Sleep target 7.5h, knee rehab.", visibility="selected", allowed_classes=["cleric"], local_only=True),
            PersonFacet(id="personal", title="Personal", kind="personal", content="Family vacation in July.", visibility="selected", allowed_agent_ids=["lisbeth"], local_only=True),
        ],
    )
    saved = person_card.save_person_card(tmp_path, card)
    p = person_card.person_card_path(tmp_path)
    if os.name == "posix":
        assert (p.stat().st_mode & 0o777) == 0o600

    # Local Cleric sees Core + Health, NOT Work or Personal
    vis_cleric, wh_cleric = person_card.resolve_visible_facets(saved, agent_id="saga", realm_class="cleric", is_local_model=True)
    assert [f.id for f in vis_cleric] == ["core", "health"]
    assert wh_cleric == []

    # Cloud Cleric MUST NOT receive Health (local_only=True hard-blocked!)
    vis_cloud, wh_cloud = person_card.resolve_visible_facets(saved, agent_id="saga", realm_class="cleric", is_local_model=False)
    assert [f.id for f in vis_cloud] == ["core"]
    assert [f.id for f in wh_cloud] == ["health"]

    # Named override: Lisbeth (Mage) sees Core + Work + Personal locally, but Personal is withheld on Cloud!
    _, local_prompt = agent_personas.active_persona_prompt(tmp_path, "lisbeth", area="knowledge_base", is_local_model=True)
    _, cloud_prompt = agent_personas.active_persona_prompt(tmp_path, "lisbeth", area="knowledge_base", is_local_model=False)
    assert "Principal Engineer" in local_prompt and "Family vacation" in local_prompt and "knee rehab" not in local_prompt
    assert "Principal Engineer" in cloud_prompt and "Family vacation" not in cloud_prompt

    # Backup stripping clears local_only facets cleanly
    stripped = person_card.strip_local_only_facets(saved)
    by_id = {f.id: f.content for f in stripped.facets}
    assert by_id["core"] and by_id["work"]
    assert by_id["health"] == "" and by_id["personal"] == ""


def test_person_card_rejects_symlink(tmp_path: Path) -> None:
    mem = tmp_path / "memory"
    mem.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text("{}", encoding="utf-8")
    (mem / "person_card.json").symlink_to(outside)
    with pytest.raises(ValueError, match="symbolic link"):
        person_card.load_person_card(tmp_path)
