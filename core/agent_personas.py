"""File-first persona.md repository under <data_root>/agents/<id>/persona.md."""

from pathlib import Path

from core import living_memory, persona_codec, skills_store, workspace_rules
from core.agent_presets import BUILTIN_AGENT_MAP, BUILTIN_AGENTS, AgentPersona
from core.agent_upgrade import RETIRED_AGENT_IDS, is_old_factory_persona
from core.agent_voice import update as update_agent_voice
from core.db import atomic_write_text
from core.realm_classes import normalize_realm_class, normalize_secondary_classes
from core.visual_identity import canonical_agent_id, canonical_theme_id


def agents_root(root: Path) -> Path:
    return root / "agents"


def _write_persona(root: Path, agent: AgentPersona) -> Path:
    base = agents_root(root)
    if base.is_symlink():
        raise ValueError("Agents directory cannot be a symbolic link")
    folder = base / agent.id
    if folder.is_symlink():
        raise ValueError("Agent persona path cannot be a symbolic link")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "persona.md"
    atomic_write_text(target, persona_codec.render_persona_md(agent))
    return target
def seed_default_agents(root: Path) -> Path:
    folder = agents_root(root)
    if folder.is_symlink():
        raise ValueError("Agents directory cannot be a symbolic link")
    folder.mkdir(parents=True, exist_ok=True)
    for agent in BUILTIN_AGENTS:
        entry = folder / agent.id
        persona = entry / "persona.md"
        if not entry.is_symlink() and not persona.is_symlink() and not persona.exists():
            _write_persona(root, agent)
    return folder
def list_agents(root: Path, saga_name_override: str = "") -> list[AgentPersona]:
    folder, loaded = seed_default_agents(root), {}
    for entry in sorted(folder.iterdir()):
        if entry.name in RETIRED_AGENT_IDS:
            continue
        pfile = entry / "persona.md"
        if not entry.is_dir() or entry.is_symlink() or entry.name.startswith(".") or not pfile.is_file() or pfile.is_symlink():
            continue
        try:
            raw = pfile.read_text(encoding="utf-8")
            if is_old_factory_persona(entry.name, raw):
                parsed = BUILTIN_AGENT_MAP[entry.name].model_copy(update={"file_path": str(pfile)})
            else:
                parsed = persona_codec.parse_persona_md(raw, entry.name, str(pfile))
        except (OSError, UnicodeError):
            continue
        if parsed is None or parsed.id in RETIRED_AGENT_IDS:
            continue
        if not parsed.builtin or parsed.id == entry.name:
            loaded[parsed.id] = parsed
    override = saga_name_override.strip()[:40]
    if "saga" in loaded and override and not loaded["saga"].customized and override != "Saga":
        loaded["saga"] = loaded["saga"].model_copy(update={"name": override})
    ordered = [loaded.get(a.id, a) for a in BUILTIN_AGENTS]
    extras = sorted((a for aid, a in loaded.items() if aid not in BUILTIN_AGENT_MAP), key=lambda a: a.name.lower())
    return ordered + extras
def get_agent(root: Path, agent_id: str | None, saga_name_override: str = "") -> AgentPersona:
    agents = list_agents(root, saga_name_override=saga_name_override)
    wanted = canonical_agent_id(persona_codec.slugify_agent(agent_id or ""))
    return next((a for a in agents if a.id == wanted), agents[0] if agents else BUILTIN_AGENTS[0])


def save_agent(root: Path, *, name: str = "", role: str = "Specialist", realm_class: str = "", secondary_classes: list[str] | None = None, mode: str = "permanent", reach: bool = False, owes_back: str = "", tagline: str = "", palette: str = "realm", follow_class_theme: bool | None = None, default_format: str = "", verbosity: str = "raw", model_provider: str = "", model_name: str = "", temperature: float = 0.2, instructions: str = "", agent_id: str = "", raw_markdown: str = "") -> AgentPersona:
    folder = seed_default_agents(root)
    editing = persona_codec.slugify_agent(agent_id)
    if raw_markdown.strip():
        parsed = persona_codec.parse_persona_md(raw_markdown, persona_codec.slugify_agent(agent_id or name))
        if parsed is None:
            raise ValueError("Provide a valid agent id or name inside persona.md frontmatter")
        if editing and parsed.id != editing:
            raise ValueError("An existing agent keeps its ID. Duplicate it to create a new agent.")
        if not editing and (folder / parsed.id).exists():
            raise ValueError("That agent ID is already in use.")
        persona = parsed
    else:
        clean_name = name.strip()[:40]
        aid = persona_codec.slugify_agent(agent_id or clean_name)
        if not clean_name or not aid:
            raise ValueError("Provide an agent name with letters or numbers")
        if not editing and (folder / aid).exists():
            raise ValueError("An agent with that ID already exists. Choose a different name.")
        prov = persona_codec.slugify_agent(model_provider or "")
        prov = prov if prov in {"ollama", "openai", "kimi", "deepseek", "gemini", "xai", "mistral", "anthropic"} else ""
        prim = normalize_realm_class(realm_class)
        secs = normalize_secondary_classes(secondary_classes, prim)
        selected_theme = canonical_theme_id(persona_codec.slugify_agent(palette or (prim or "realm")) or "realm")
        follows_class = selected_theme == (prim or "realm") if follow_class_theme is None else follow_class_theme
        persona = AgentPersona(
            id=aid, name=clean_name, role=(role.strip() or "Specialist")[:64], realm_class=prim, secondary_classes=secs,
            mode="summoned" if str(mode).strip().lower() == "summoned" else "permanent", reach=bool(reach), owes_back=owes_back.strip()[:240],
            tagline=tagline.strip()[:160], palette=selected_theme,
            follow_class_theme=follows_class, default_format=persona_codec.slugify_agent(default_format or ""), verbosity=persona_codec.normalize_verbosity(verbosity),
            model_provider=prov, model_name=model_name.strip()[:120] if prov else "",
            temperature=max(0.0, min(1.0, float(temperature))), instructions=instructions.strip()[:3000], builtin=aid in BUILTIN_AGENT_MAP,
        )
    if persona.id in RETIRED_AGENT_IDS:
        raise ValueError("This starter agent ID is retired. Choose another name or ID.")
    target = _write_persona(root, persona)
    return persona_codec.parse_persona_md(target.read_text(encoding="utf-8"), persona.id, str(target)) or persona
def set_agent_verbosity(root: Path, agent_id: str, verbosity: str) -> AgentPersona:
    aid = persona_codec.slugify_agent(agent_id)
    found = next((a for a in list_agents(root) if a.id == aid), None)
    if found is None:
        raise ValueError(f"Agent not found: {agent_id}")
    updated = found.model_copy(update={"verbosity": persona_codec.normalize_verbosity(verbosity)})
    target = _write_persona(root, updated)
    return persona_codec.parse_persona_md(target.read_text(encoding="utf-8"), updated.id, str(target)) or updated


def delete_agent(root: Path, agent_id: str) -> bool:
    aid = persona_codec.slugify_agent(agent_id)
    if not aid:
        return False
    if aid in BUILTIN_AGENT_MAP:
        raise ValueError("Starter agents can be edited or restored.")
    base = agents_root(root)
    folder, pfile = base / aid, base / aid / "persona.md"
    if base.is_symlink() or folder.is_symlink() or pfile.is_symlink() or not pfile.is_file():
        return False
    update_agent_voice(root, aid, None)
    pfile.unlink()
    if folder.is_dir() and not any(folder.iterdir()):
        folder.rmdir()
    return True


def reset_agent(root: Path, agent_id: str) -> AgentPersona:
    aid = persona_codec.slugify_agent(agent_id)
    builtin = BUILTIN_AGENT_MAP.get(aid)
    if builtin is None:
        raise ValueError("Only built-in agents can be reset to default")
    return builtin.model_copy(update={"file_path": str(_write_persona(root, builtin)), "customized": False})
def restore_default_team(root: Path) -> list[AgentPersona]:
    return list_agents(root)
def active_persona_prompt(root: Path, agent_id: str | None, saga_name_override: str = "", *, area: str = "", query: str = "", is_local_model: bool = True) -> tuple[AgentPersona, str]:
    agent = get_agent(root, agent_id, saga_name_override=saga_name_override)
    return agent, "\n\n".join(p for p in (persona_codec.build_persona_prompt(agent), living_memory.build_memory_prompt_block(root, area, agent_id=agent.id, realm_class=agent.realm_class, is_local_model=is_local_model), workspace_rules.build_area_rules_prompt(root, area), skills_store.build_skills_prompt_block(root, query=query, realm_class=agent.realm_class)) if p)
