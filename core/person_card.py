"""File-first Person Card storage (0600 JSON), per-agent facet filter & hard cloud privacy guard."""

from __future__ import annotations

import os
import re
from pathlib import Path

from core.agent_presets import AgentPersona
from core.json_store import load_model_json, save_model_json, store_lock
from core.module_contracts import RealmClass
from core.person_contracts import PersonCardState, PersonFacet

_SAFE_AGENT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")


def default_person_card() -> PersonCardState:
    """Return empty, non-intrusive starter facets (zero prompt bloat until user fills them)."""
    return PersonCardState(facets=[
        PersonFacet(id="core", title="Core Identity & Style", kind="core", visibility="all", local_only=False),
        PersonFacet(id="work", title="Work & Expertise", kind="work", visibility="selected", allowed_classes=["mage", "warrior", "hunter", "bard"], local_only=False),
        PersonFacet(id="health", title="Health & Wellbeing", kind="health", visibility="selected", allowed_classes=["cleric"], local_only=True),
        PersonFacet(id="personal", title="Personal & Goals", kind="personal", visibility="none", local_only=True),
    ])


def person_card_path(root: Path) -> Path:
    mem_dir = root / "memory"
    path = mem_dir / "person_card.json"
    if root.is_symlink() or mem_dir.is_symlink() or path.is_symlink():
        raise ValueError("Person Card path cannot be a symbolic link")
    return path


def load_person_card(root: Path) -> PersonCardState:
    path = person_card_path(root)
    with store_lock(path):
        state = load_model_json(path, PersonCardState, default_person_card)
    return state if state.facets else default_person_card()


def save_person_card(root: Path, card: PersonCardState) -> PersonCardState:
    seen: set[str] = set()
    clean_facets: list[PersonFacet] = []
    for f in card.facets[:16]:
        if f.id in seen:
            continue
        seen.add(f.id)
        ids = [a.strip().lower() for a in f.allowed_agent_ids if _SAFE_AGENT_RE.fullmatch(a.strip().lower())]
        clean_facets.append(f.model_copy(update={"allowed_agent_ids": list(dict.fromkeys(ids))}))
    clean = card.model_copy(update={"facets": clean_facets or default_person_card().facets})
    path = person_card_path(root)
    with store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        saved = save_model_json(clean, path, PersonCardState)
        if os.name == "posix" and path.is_file():
            os.chmod(path, 0o600)
        return saved


def resolve_visible_facets(
    card: PersonCardState,
    *,
    agent_id: str = "",
    realm_class: RealmClass | None = None,
    is_local_model: bool = True,
    include_empty: bool = False,
) -> tuple[list[PersonFacet], list[PersonFacet]]:
    """Return ``(visible_facets, withheld_cloud_facets)`` for an agent & model trust level."""
    aid = agent_id.strip().lower()
    visible: list[PersonFacet] = []
    withheld: list[PersonFacet] = []
    for facet in card.facets:
        if not facet.enabled or facet.visibility == "none":
            continue
        if not include_empty and not facet.content.strip():
            continue
        matched = (
            facet.visibility == "all"
            or (bool(aid) and aid in facet.allowed_agent_ids)
            or (realm_class is not None and realm_class in facet.allowed_classes)
        )
        if not matched:
            continue
        if facet.local_only and not is_local_model:
            withheld.append(facet)
            continue
        visible.append(facet)
    return visible, withheld


def build_person_card_prompt_block(
    root: Path,
    *,
    agent_id: str = "",
    realm_class: RealmClass | None = None,
    is_local_model: bool = True,
    max_chars: int = 2000,
) -> str:
    """Render visible Person Card facets as bounded, injection-guarded XML context."""
    try:
        card = load_person_card(root)
    except ValueError:
        return ""
    visible, _ = resolve_visible_facets(card, agent_id=agent_id, realm_class=realm_class, is_local_model=is_local_model)
    header_bits = [
        b for b in (
            f"Name: {card.display_name.strip()}" if card.display_name.strip() else "",
            f"Languages: {card.preferred_languages.strip()}" if card.preferred_languages.strip() else "",
            f"Timezone: {card.timezone_label.strip()}" if card.timezone_label.strip() else "",
        ) if b
    ]
    if not visible and not header_bits:
        return ""
    lines = ["<person_card>"]
    if header_bits:
        lines.append(" · ".join(header_bits))
    for facet in visible:
        body = facet.content.strip().replace("</person_card>", "")
        lines.append(f"## {facet.title}\n{body}")
    text = "\n".join(lines)[: max(240, max_chars - 16)]
    return f"{text}\n</person_card>"


def strip_local_only_facets(card: PersonCardState) -> PersonCardState:
    """Return a backup-safe copy with ``local_only`` facet contents cleared."""
    safe_facets = [f.model_copy(update={"content": ""}) if f.local_only else f for f in card.facets]
    return card.model_copy(update={"facets": safe_facets})


def agent_visibility_map(card: PersonCardState, agents: list[AgentPersona]) -> dict[str, list[dict[str, object]]]:
    """Summarize which Person Card facets each agent can access (for Agent Editor & previews)."""
    out: dict[str, list[dict[str, object]]] = {}
    for ag in agents:
        vis, _ = resolve_visible_facets(card, agent_id=ag.id, realm_class=ag.realm_class, is_local_model=True, include_empty=True)
        out[ag.id] = [
            {"id": f.id, "title": f.title, "local_only": f.local_only, "has_content": bool(f.content.strip())}
            for f in vis
        ]
    return out
