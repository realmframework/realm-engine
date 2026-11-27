"""Owner-authorized updates to an agent's output voice."""

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException

from core import agent_personas, agent_voice
from core.contracts import AgentSpeechProfile, WorkspaceConfig
from core.visual_identity import canonical_agent_id
from features.ui import workspace
from features.ui.privacy import require_local


def read_profiles(root: Path) -> dict[str, AgentSpeechProfile] | None:
    try:
        return agent_voice.profiles(root)
    except (OSError, ValueError):
        return None


def confirm_reply_voice(payload: dict[str, object]) -> None:
    agent_id = payload.get("reply_agent_id")
    if agent_id is None:
        return
    if not isinstance(agent_id, str) or not (0 < len(agent_id) <= 64):
        raise HTTPException(status_code=400, detail="Invalid speech agent.")
    profiles = read_profiles(workspace.REPO_ROOT)
    if profiles is None:
        raise HTTPException(status_code=503, detail="Could not read agent voice preferences.")
    saved = profiles.get(canonical_agent_id(agent_id))
    exact = payload.get("exact_voice") is True
    if saved is None and not exact:
        return
    if saved is None or not exact or saved.model != payload.get("model") or saved.voice != payload.get("voice"):
        raise HTTPException(status_code=409, detail="Agent voice settings have changed.")


def build_router(get_config: Callable[[], WorkspaceConfig]) -> APIRouter:
    router = APIRouter(prefix="/api/agents")

    def update_agent_voice(agent_id: str, profile: AgentSpeechProfile | None) -> dict[str, AgentSpeechProfile | None]:
        with workspace.STATE_LOCK:
            root, config = workspace.REPO_ROOT, get_config()
            if not any(agent.id == agent_id for agent in agent_personas.list_agents(root, config.agent_name)):
                raise HTTPException(status_code=404, detail="Agent not found.")
            if profile is not None:
                require_local(config, agent_voice.speech_provider(profile.model), profile.model)
            try:
                agent_voice.update(root, agent_id, profile)
            except (OSError, ValueError) as exc:
                raise HTTPException(status_code=400, detail="Could not save voice preferences.") from exc
        return {"profile": profile}

    @router.put("/{agent_id}/speech")
    def set_agent_voice(agent_id: str, profile: AgentSpeechProfile) -> dict[str, AgentSpeechProfile | None]:
        return update_agent_voice(agent_id, profile)

    @router.delete("/{agent_id}/speech")
    def reset_agent_voice(agent_id: str) -> dict[str, AgentSpeechProfile | None]:
        return update_agent_voice(agent_id, None)

    return router
