"""Local 0600 storage for 1-click Terminal Command Bookmarks / Snippets."""

import json
import uuid
from pathlib import Path
from threading import RLock

from pydantic import Field

from core.contracts import StrictModel
from core.db import atomic_write_text, backup_corrupt_file
from core.runtime import data_root

_LOCK = RLock()


class TerminalSnippet(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    title: str = Field(..., min_length=1, max_length=100)
    command: str = Field(..., min_length=1, max_length=4000)
    category: str = Field(default="General", max_length=40)
    description: str = Field(default="", max_length=240)
    pinned: bool = False


class TerminalSnippetState(StrictModel):
    schema_version: int = 1
    snippets: list[TerminalSnippet] = Field(default_factory=list, max_length=200)


class TerminalSnippetUpsert(StrictModel):
    id: str = Field(default="", max_length=48)
    title: str = Field(..., min_length=1, max_length=100)
    command: str = Field(..., min_length=1, max_length=4000)
    category: str = Field(default="General", max_length=40)
    description: str = Field(default="", max_length=240)
    pinned: bool = False


def _store_path() -> Path:
    return data_root() / "terminal_snippets.json"


def _load() -> TerminalSnippetState:
    path = _store_path()
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Terminal snippets file cannot be a symbolic link.")
    with _LOCK:
        if not path.is_file():
            return TerminalSnippetState()
        try:
            return TerminalSnippetState.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            backup_corrupt_file(path, mode=0o600)
            return TerminalSnippetState()


def _save(state: TerminalSnippetState) -> TerminalSnippetState:
    path = _store_path()
    if path.is_symlink() or path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Terminal snippets file cannot be a symbolic link.")
    with _LOCK:
        atomic_write_text(path, state.model_dump_json(indent=2), mode=0o600)
    return state


def list_snippets() -> list[dict[str, object]]:
    items = _load().snippets
    items.sort(key=lambda s: (0 if s.pinned else 1, s.category.lower(), s.title.lower()))
    return [s.model_dump() for s in items]


def upsert_snippet(req: TerminalSnippetUpsert) -> tuple[dict[str, object], list[dict[str, object]]]:
    with _LOCK:
        st = _load()
        sid = req.id.strip() or f"cmd_{uuid.uuid4().hex[:8]}"
        item = TerminalSnippet(
            id=sid, title=req.title.strip(), command=req.command.strip(),
            category=req.category.strip() or "General", description=req.description.strip(), pinned=req.pinned,
        )
        st.snippets = [item if s.id == sid else s for s in st.snippets]
        if not any(s.id == sid for s in st.snippets):
            st.snippets.append(item)
        _save(st)
        return item.model_dump(), list_snippets()


def delete_snippet(snippet_id: str) -> list[dict[str, object]]:
    with _LOCK:
        st = _load()
        st.snippets = [s for s in st.snippets if s.id != snippet_id]
        _save(st)
        return list_snippets()
