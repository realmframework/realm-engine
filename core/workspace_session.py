"""Per-workspace open tab session store (files, chats, diffs & non-private browser tabs, 0600 JSON)."""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Literal

from pydantic import Field

from core import json_store as js
from core import runtime
from core.contracts import StrictModel

_SCOPE_RE = re.compile(r"[^a-zA-Z0-9_.,:-]+")
_MAX_SCOPES = 60


class WorkspaceTabSnapshot(StrictModel):
    kind: Literal["chat", "file", "diff"] = "chat"
    chat_id: str = Field(default="", max_length=120)
    doc_id: str = Field(default="", max_length=320)
    title: str = Field(default="", max_length=200)
    agent_id: str = Field(default="", max_length=64)
    md_mode: Literal["preview", "raw", "split"] = "preview"
    preview: bool = False
    pinned: bool = False
    rel_path: str = Field(default="", max_length=320)
    staged: bool = False
    commit: str = Field(default="", max_length=64)
    view_mode: Literal["split", "inline"] = "split"


class BrowserTabSnapshot(StrictModel):
    url: str = Field(..., min_length=4, max_length=500)
    title: str = Field(default="", max_length=200)


class WorkspaceSessionPayload(StrictModel):
    scope: str = Field(..., min_length=1, max_length=200)
    tabs: list[WorkspaceTabSnapshot] = Field(default_factory=list, max_length=24)
    active_index: int = Field(default=0, ge=0, le=24)
    browser_open: bool = False
    browser_tabs: list[BrowserTabSnapshot] = Field(default_factory=list, max_length=12)
    browser_active_index: int = Field(default=0, ge=0, le=12)
    updated_at: str = Field(default="", max_length=64)


def sanitize_scope(scope: str) -> str:
    clean = _SCOPE_RE.sub("_", scope.strip())[:160].strip("_")
    return clean or "global"


def session_store_path(root: Path | None = None) -> Path:
    return (root or runtime.data_root()) / "workspace_sessions.json"


def _read_all(path: Path) -> dict[str, dict[str, object]]:
    if path.is_symlink():
        raise ValueError("Workspace session store cannot be a symbolic link.")
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def load_workspace_session(scope: str, root: Path | None = None) -> WorkspaceSessionPayload:
    key = sanitize_scope(scope)
    path = session_store_path(root)
    with js.store_lock(path):
        data = _read_all(path)
        entry = data.get(key)
        if isinstance(entry, dict):
            try:
                return WorkspaceSessionPayload.model_validate({**entry, "scope": key})
            except Exception:
                pass
    return WorkspaceSessionPayload(scope=key)


def save_workspace_session(payload: WorkspaceSessionPayload, root: Path | None = None) -> WorkspaceSessionPayload:
    key = sanitize_scope(payload.scope)
    saved = payload.model_copy(update={"scope": key, "updated_at": payload.updated_at or js.utc_now()})
    path = session_store_path(root)
    with js.store_lock(path):
        data = _read_all(path)
        data[key] = saved.model_dump()
        if len(data) > _MAX_SCOPES:
            ordered = sorted(data.items(), key=lambda kv: str(kv[1].get("updated_at") or ""), reverse=True)[:_MAX_SCOPES]
            data = dict(ordered)
        path.parent.mkdir(parents=True, exist_ok=True)
        js.atomic_write_text(path, json.dumps(data, indent=2))
        if sys.platform != "win32":
            os.chmod(path, 0o600)
    return saved
