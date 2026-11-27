"""Inventory, declarative .realm-pack.zip export, safe inspection & atomic import."""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

from core import agent_personas, persona_codec, skills_store
from core.agent_presets import AgentPersona
from core.agent_upgrade import RETIRED_AGENT_IDS
from core.agentic_contracts import SkillSpec
from core.json_store import (
    area_store_path,
    load_model_json,
    save_model_json,
    store_lock,
    utc_now,
)
from core.module_contracts import ModulePreference, ModulesState
from core.module_registry import MODULE_CATALOG, READY_MODULE_IDS
from core.pack_contracts import BlueprintPackManifest, PackExportRequest
from core.workflow_contracts import WorkflowDefinition, WorkflowState, inactive_import
from features.creator_packs import codec


def _pack_slug(raw: str) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "-", str(raw or "").strip().lower()).strip("-_")[:48]
    return clean if len(clean) >= 2 else "realm-blueprint"
def _load_workflows(root: Path, area: str) -> list[WorkflowDefinition]:
    if not area:
        return []
    try:
        path = area_store_path(area, "workflows.json", root)
    except ValueError:
        return []
    return load_model_json(path, WorkflowState, WorkflowState).workflows if path.is_file() and not path.is_symlink() else []
def get_pack_inventory(root: Path, area: str) -> dict[str, object]:
    agents, skills, workflows = agent_personas.list_agents(root), skills_store.list_skills(root), _load_workflows(root, area)
    ready_mods = [{"id": m.id, "name": m.name, "recommended_class": m.recommended_class} for m in MODULE_CATALOG if m.status == "ready"]
    return {
        "agents": [{"id": a.id, "name": a.name, "realm_class": a.realm_class, "customized": a.customized} for a in agents],
        "skills": [{"slug": s.slug, "name": s.name, "description": s.description} for s in skills],
        "workflows": [{"id": w.id, "name": w.name, "node_count": len(w.nodes)} for w in workflows],
        "ready_modules": ready_mods,
    }


def export_pack_bytes(root: Path, area: str, payload: PackExportRequest) -> tuple[str, bytes]:
    all_agents = {a.id: a for a in agent_personas.list_agents(root)}
    all_skills = {s.slug: s for s in skills_store.list_skills(root)}
    all_wfs = {w.id: w for w in _load_workflows(root, area)}

    sel_agents = [all_agents[aid] for aid in payload.agent_ids if aid in all_agents][:32]
    sel_skills = [all_skills[sl] for sl in payload.skill_slugs if sl in all_skills][:40]
    sel_wfs = [all_wfs[wid] for wid in payload.workflow_ids if wid in all_wfs][:24]
    sel_mods = [m for m in payload.modules if m in READY_MODULE_IDS][:16]
    if not (sel_agents or sel_skills or sel_wfs or sel_mods):
        raise ValueError("Select at least one module, agent, skill, or workflow to export")

    pid = _pack_slug(payload.name)
    manifest = BlueprintPackManifest(
        pack_id=pid, name=payload.name.strip()[:80], description=payload.description.strip()[:300],
        author=payload.author.strip()[:80], created_at=utc_now(),
        modules=sel_mods, agent_ids=[a.id for a in sel_agents],
        skill_slugs=[s.slug for s in sel_skills], workflow_ids=[w.id for w in sel_wfs],
    )
    return f"{pid}.realm-pack.zip", codec.build_pack_zip(manifest, sel_agents, sel_skills, sel_wfs)


def _preview_dict(parsed: dict[str, object]) -> dict[str, object]:
    manifest = cast(BlueprintPackManifest, parsed["manifest"])
    agents = cast(list[AgentPersona], parsed["agents"])
    skills = cast(list[SkillSpec], parsed["skills"])
    workflows = cast(list[WorkflowDefinition], parsed["workflows"])
    return {
        "manifest": manifest.model_dump(),
        "agents": [{"id": a.id, "name": a.name, "realm_class": a.realm_class} for a in agents],
        "skills": [{"slug": s.slug, "name": s.name, "description": s.description} for s in skills],
        "workflows": [{"id": w.id, "name": w.name, "node_count": len(w.nodes)} for w in workflows],
        "modules": manifest.modules,
    }


def inspect_pack_bytes(raw_bytes: bytes) -> dict[str, object]:
    return _preview_dict(codec.parse_pack_zip(raw_bytes))


def _enable_modules_safe(root: Path, mod_ids: list[str]) -> list[str]:
    if not mod_ids:
        return []
    path = root / "modules.json"
    if path.is_symlink():
        raise ValueError("modules.json cannot be a symbolic link")
    with store_lock(path):
        state = load_model_json(path, ModulesState, ModulesState)
        applied: list[str] = []
        for mid in mod_ids:
            if mid not in READY_MODULE_IDS:
                continue
            prev = state.modules.get(mid)
            state.modules[mid] = ModulePreference(enabled=True, bound_agent_id=prev.bound_agent_id if prev else "")
            applied.append(mid)
        if applied:
            save_model_json(state, path, ModulesState)
        return applied


def import_pack_bytes(root: Path, area: str, raw_bytes: bytes) -> dict[str, object]:
    parsed = codec.parse_pack_zip(raw_bytes)
    manifest = cast(BlueprintPackManifest, parsed["manifest"])
    agents = cast(list[AgentPersona], parsed["agents"])
    skills = cast(list[SkillSpec], parsed["skills"])
    workflows = cast(list[WorkflowDefinition], parsed["workflows"])

    existing_agents = {ag.id for ag in agent_personas.list_agents(root)} | RETIRED_AGENT_IDS
    existing_skills = {sk.slug for sk in skills_store.list_skills(root)}
    new_agents = {ag.id: ag for ag in agents if ag.id not in existing_agents}
    new_skills = {sk.slug: sk for sk in skills if sk.slug not in existing_skills}
    for ag in new_agents.values():
        agent_personas.save_agent(root, agent_id=ag.id, raw_markdown=persona_codec.render_persona_md(ag))
    for sk in new_skills.values():
        skills_store.write_skill(root, sk.model_copy(update={"enabled": False}))
    wf_added = 0
    if workflows and area:
        wf_path = area_store_path(area, "workflows.json", root)
        with store_lock(wf_path):
            wf_state = load_model_json(wf_path, WorkflowState, WorkflowState)
            existing_ids = {w.id for w in wf_state.workflows}
            for wf in workflows:
                if wf.id not in existing_ids:
                    wf_state.workflows.append(inactive_import(wf))
                    existing_ids.add(wf.id)
                    wf_added += 1
            if wf_added:
                wf_path.parent.mkdir(parents=True, exist_ok=True)
                save_model_json(wf_state, wf_path, WorkflowState)
    enabled_mods = _enable_modules_safe(root, manifest.modules)
    return {
        "imported": {
            "agents": len(new_agents),
            "skills": len(new_skills),
            "workflows": wf_added,
            "modules": enabled_mods,
        },
        "preview": _preview_dict(parsed),
    }
