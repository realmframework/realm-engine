"""Portable personas and voice preferences for the workspace backup."""

from pathlib import Path

from fastapi import HTTPException

from core import agent_personas, agent_voice, persona_codec
from core.agent_presets import BUILTIN_AGENT_MAP, AgentPersona
from core.agent_upgrade import RETIRED_AGENT_IDS
from core.ai_stream import require_local_policy
from core.contracts import WorkspaceConfig
from core.credential_documents import is_credential_document
from features.ui.backup_archive import MAX_MEMBERS, bounded_bytes

_PERSONAS = "realm_meta/agents/"
VOICE_MEMBER = "realm_meta/agent_voice.json"


def _custom_id(agent_id: str) -> bool:
    return bool(agent_id and persona_codec.slugify_agent(agent_id) == agent_id
                and agent_id not in BUILTIN_AGENT_MAP and agent_id not in RETIRED_AGENT_IDS)


def _persona_member(agent_id: str) -> str:
    return f"{_PERSONAS}{agent_id}.md"


def _persona_path(root: Path, agent_id: str) -> Path:
    base = agent_personas.agents_root(root)
    folder = base / agent_id
    target = folder / "persona.md"
    if base.is_symlink() or folder.is_symlink() or target.is_symlink():
        raise ValueError("Persona storage cannot be a symbolic link.")
    if (base.exists() and not base.is_dir()) or (folder.exists() and not folder.is_dir()):
        raise ValueError("Persona storage conflicts with a file.")
    return target


def _parse(agent_id: str, raw: bytes) -> AgentPersona:
    text = raw.decode("utf-8")
    if is_credential_document(f"{agent_id}.md", text):
        raise ValueError("A persona contains a credential document.")
    agent = persona_codec.parse_persona_md(text, agent_id)
    if agent is None or agent.id != agent_id:
        raise ValueError("A backed-up persona must match its agent ID.")
    return agent


def export_agent_settings(root: Path) -> dict[str, bytes]:
    base = agent_personas.agents_root(root)
    if base.is_symlink():
        raise ValueError("Agents directory cannot be a symbolic link.")
    snapshots: dict[str, bytes] = {}
    exported_ids = set(BUILTIN_AGENT_MAP)
    for path in sorted(base.iterdir()) if base.is_dir() else ():
        legacy_file = path.suffix == ".md" and path.is_file()
        if path.is_symlink() or not (legacy_file or path.is_dir()):
            continue
        agent_id = path.stem if legacy_file else path.name
        if not _custom_id(agent_id):
            continue
        target = path if legacy_file else _persona_path(root, agent_id)
        if not target.is_file():
            continue
        raw = bounded_bytes(target)
        if is_credential_document(target.name, raw.decode("utf-8")):
            continue
        member = _persona_member(agent_id)
        if member not in snapshots or not legacy_file:
            snapshots[member] = persona_codec.render_persona_md(_parse(agent_id, raw)).encode()
            exported_ids.add(agent_id)
            if len(snapshots) > MAX_MEMBERS:
                raise HTTPException(status_code=413, detail="The agent collection exceeds the backup item limit.")
    voices = {aid: profile for aid, profile in agent_voice.profiles(root).items() if aid in exported_ids}
    if voices:
        snapshots[VOICE_MEMBER] = agent_voice.encode_profiles(voices)
    return snapshots


def imported_personas(entries: dict[str, bytes]) -> dict[str, AgentPersona]:
    personas: dict[str, AgentPersona] = {}
    for name, raw in entries.items():
        if not name.startswith(_PERSONAS) or not name.endswith(".md"):
            continue
        agent_id = name[len(_PERSONAS):-3]
        if _custom_id(agent_id):
            personas[agent_id] = _parse(agent_id, raw)
    return personas


def new_personas(root: Path, personas: dict[str, AgentPersona]) -> dict[str, AgentPersona]:
    return {aid: agent for aid, agent in personas.items() if not _persona_path(root, aid).exists()}


def plan_personas(
    root: Path, personas: dict[str, AgentPersona], reviewed_ids: set[str],
) -> tuple[list[tuple[Path, bytes]], set[str]]:
    writes: list[tuple[Path, bytes]] = []
    handled: set[str] = set()
    for aid, agent in personas.items():
        path = _persona_path(root, aid)
        canonical = persona_codec.render_persona_md(agent)
        if path.exists():
            existing = _parse(aid, bounded_bytes(path))
            if persona_codec.render_persona_md(existing) != canonical:
                continue
        elif aid in reviewed_ids:
            writes.append((path, canonical.encode()))
        else:
            continue
        handled.add(aid)
    return writes, handled


def plan_voices(
    entries: dict[str, bytes], root: Path, config: WorkspaceConfig, handled_personas: set[str],
) -> tuple[tuple[Path, bytes] | None, int]:
    if (raw := entries.get(VOICE_MEMBER)) is None:
        return None, 0
    current = agent_voice.profiles(root)
    additions = {}
    skipped = 0
    for aid, profile in agent_voice.decode_profiles(raw).items():
        if aid not in BUILTIN_AGENT_MAP and aid not in handled_personas:
            skipped += 1
            continue
        if aid in current:
            skipped += int(current[aid] != profile)
            continue
        try:
            require_local_policy(config, agent_voice.speech_provider(profile.model), profile.model)
        except HTTPException as exc:
            if exc.status_code != 403:
                raise
            skipped += 1
            continue
        additions[aid] = profile
    if not additions:
        return None, skipped
    return (agent_voice.profile_path(root), agent_voice.encode_profiles({**current, **additions})), skipped


def persona_members(handled: set[str]) -> set[str]:
    return {_persona_member(aid) for aid in handled}
