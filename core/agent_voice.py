"""User-owned speech preferences kept out of importable persona files."""

from pathlib import Path
from typing import Annotated

from pydantic import Field, TypeAdapter

from core.contracts import AgentSpeechProfile
from core.db import atomic_write_text
from core.json_store import store_lock
from core.visual_identity import AGENT_ID_ALIASES, canonical_agent_id

_PROFILES = TypeAdapter(Annotated[dict[str, AgentSpeechProfile], Field(max_length=256)])
_MAX_BYTES = 256 * 1024


def _path(root: Path) -> Path:
    target = root / "agent_voice.json"
    if root.is_symlink() or target.is_symlink() or target.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Voice preferences must be stored in the local data folder.")
    return target


def _read(path: Path) -> dict[str, AgentSpeechProfile]:
    try:
        with path.open("rb") as source:
            raw = source.read(_MAX_BYTES + 1)
    except FileNotFoundError:
        return {}
    if len(raw) > _MAX_BYTES:
        raise ValueError("Voice preferences exceed the storage limit.")
    saved = _PROFILES.validate_json(raw)
    for old_id, active_id in AGENT_ID_ALIASES.items():
        legacy = saved.pop(old_id, None)
        if legacy is not None:
            saved.setdefault(active_id, legacy)
    return saved


def profiles(root: Path) -> dict[str, AgentSpeechProfile]:
    path = _path(root)
    with store_lock(path):
        return _read(path)


def update(root: Path, agent_id: str, profile: AgentSpeechProfile | None) -> None:
    path = _path(root)
    with store_lock(path):
        saved = _read(path)
        agent_id = canonical_agent_id(agent_id)
        if profile is None:
            if saved.pop(agent_id, None) is None:
                return
        else:
            saved[agent_id] = profile
        encoded = _PROFILES.dump_json(_PROFILES.validate_python(saved), indent=2)
        if len(encoded) > _MAX_BYTES:
            raise ValueError("Voice preferences exceed the storage limit.")
        atomic_write_text(path, encoded.decode("utf-8"))


def speech_provider(model: str) -> str:
    if model.startswith("openai"):
        return "openai"
    return "elevenlabs" if model.startswith("elevenlabs") else "ollama"


def select_voice(voice: str, supported: bool, default: str, exact: bool) -> str:
    if supported:
        return voice
    if exact and voice != "default":
        raise ValueError("The selected voice is unavailable.")
    return default
