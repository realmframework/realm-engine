"""Bind persona approval to one archive and its current restore destination."""

import hashlib
import secrets
import time
from pathlib import Path

from fastapi import HTTPException

from core.agent_presets import AgentPersona
from core.contracts import WorkspaceConfig
from core.persona_codec import render_persona_md

_REVIEW_SECONDS = 15 * 60
_MAX_REVIEWS = 16


def review_restore(
    pending: dict[str, tuple[tuple[object, ...], float]],
    raw: bytes,
    target: Path,
    config: WorkspaceConfig,
    candidates: dict[str, AgentPersona],
    token: str,
) -> dict[str, object] | None:
    """Run under the workspace state lock. Keep only a bounded set of single-use tickets."""
    identity = target.stat()
    scope = (
        hashlib.sha256(raw).digest(), target, identity.st_dev, identity.st_ino,
        tuple(config.active_dirs), config.strict_local_only, tuple(sorted(candidates)),
    )
    now = time.monotonic()
    if token:
        saved = pending.pop(token, None)
        if saved is None or saved[0] != scope or saved[1] <= now:
            raise HTTPException(status_code=409, detail="The agent review expired or changed. Choose the ZIP again to review it.")
        return None
    for key, (_, deadline) in list(pending.items()):
        if deadline <= now:
            del pending[key]
    if len(pending) >= _MAX_REVIEWS:
        del pending[next(iter(pending))]
    token = secrets.token_urlsafe(24)
    pending[token] = (scope, now + _REVIEW_SECONDS)
    return {"agent_review": {"token": token, "agents": [
        {"name": agent.name, "persona": render_persona_md(agent)} for agent in candidates.values()
    ]}}
