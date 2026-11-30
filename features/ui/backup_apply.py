"""Validate a complete restore plan before making reversible, non-destructive changes."""

import os
from collections.abc import Callable
from contextlib import ExitStack, suppress
from pathlib import Path

from fastapi import HTTPException

from core.agent_presets import AgentPersona
from core.contracts import WorkspaceConfig
from core.credential_documents import is_credential_document
from core.db import atomic_write_bytes
from core.json_store import store_lock
from core.linked_vaults import cache_index_for_dir, is_linked_vault
from core.module_state import MODULES_FILENAME, load_modules_state
from features.ui import chat_store, folders, workspace
from features.ui.backup_agents import (
    VOICE_MEMBER,
    persona_members,
    plan_personas,
    plan_voices,
)
from features.ui.backup_archive import (
    MAX_ARCHIVE_BYTES,
    bounded_bytes,
    is_backup_doc_path,
    is_backup_meta_member,
    is_restorable_guide,
)
from features.ui.backup_meta import (
    area_sidecar_paths,
    plan_area_sidecars,
    plan_portable_meta,
)
from features.ui.backup_state import restored_state


def apply_restore(
    entries: dict[str, bytes],
    active: WorkspaceConfig,
    activate: Callable[[WorkspaceConfig], dict[str, object]],
    personas: dict[str, AgentPersona],
    reviewed_ids: set[str],
) -> dict[str, object]:
    if is_linked_vault(active.knowledge_dir, workspace.REPO_ROOT):
        raise HTTPException(status_code=403, detail="Linked folders are read-safe — restore backups into a managed workspace instead.")
    target = workspace.resolve_safe_knowledge_dir(active.knowledge_dir)
    sidecars = area_sidecar_paths(entries, active.knowledge_dir, workspace.REPO_ROOT)
    module_preferences = workspace.REPO_ROOT / MODULES_FILENAME
    with ExitStack() as locks:
        for path in sorted({*sidecars.values(), module_preferences} if sidecars else sidecars.values()):
            locks.enter_context(store_lock(path))
        writes = plan_area_sidecars(entries, sidecars)
        if writes and not module_preferences.exists() and not module_preferences.is_symlink():
            writes[module_preferences] = load_modules_state(workspace.REPO_ROOT).model_dump_json(indent=2).encode("utf-8")
        return _apply_restore(entries, active, activate, personas, reviewed_ids, target, writes)


def _apply_restore(
    entries: dict[str, bytes],
    active: WorkspaceConfig,
    activate: Callable[[WorkspaceConfig], dict[str, object]],
    personas: dict[str, AgentPersona],
    reviewed_ids: set[str],
    target: Path,
    sidecar_writes: dict[Path, bytes],
) -> dict[str, object]:
    chat_path = chat_store.area_chat_path(active.knowledge_dir)
    config, chats = restored_state(entries, active, target, chat_path)
    planned: list[tuple[Path, bytes]] = []
    wanted_folders = [folders.contained_path(target, name.rstrip("/")) for name in entries if name.endswith("/")]
    if any(folder.exists() and not folder.is_dir() for folder in wanted_folders):
        raise HTTPException(status_code=409, detail="A restored folder conflicts with an existing file. Choose a new workspace.")
    for name, raw in entries.items():
        if not is_restorable_guide(name):
            continue
        if is_credential_document(Path(name).name, raw.decode("utf-8", errors="replace")):
            raise ValueError("Backup contains a credential file")
        path = folders.contained_path(target, name)
        if path.exists():
            if not path.is_file() or bounded_bytes(path) != raw:
                raise HTTPException(status_code=409, detail="An existing guide differs. Restore into a new workspace to keep both versions.")
        else:
            planned.append((path, raw))
    meta_restores = plan_portable_meta(entries, workspace.REPO_ROOT)
    persona_writes, handled = plan_personas(workspace.REPO_ROOT, personas, reviewed_ids)
    voice_write, skipped_voices = plan_voices(entries, workspace.REPO_ROOT, config, handled)
    metadata = {workspace.WORKSPACE_FILE, chat_path, cache_index_for_dir(target, workspace.REPO_ROOT), *sidecar_writes}
    if voice_write is not None:
        metadata.add(voice_write[0])
    original = {p: bounded_bytes(p, MAX_ARCHIVE_BYTES) if p.exists() else None for p in metadata}
    if any(p.is_symlink() for p in metadata) or chat_path.with_suffix(".json.tmp").is_symlink():
        raise ValueError("Restore storage cannot be a symbolic link")
    created: list[Path] = []
    directories: list[Path] = []
    private_personas = {path for path, _ in persona_writes}
    create_flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    try:
        for path, raw in [(folder / "__folder_only__", b"") for folder in wanted_folders] + planned + meta_restores + persona_writes:
            missing: list[Path] = []
            parent = path.parent
            while not parent.exists():
                missing.append(parent)
                parent = parent.parent
            for directory in reversed(missing):
                directory.mkdir()
                directories.append(directory)
            if path.name == "__folder_only__":
                continue
            mode = 0o600 if path in private_personas else 0o666
            with os.fdopen(os.open(path, create_flags, mode), "wb") as handle:
                created.append(path)
                handle.write(raw)
        chat_store.save_chats(chats, chat_path)
        for path, raw in sidecar_writes.items():
            atomic_write_bytes(path, raw)
        if voice_write is not None:
            atomic_write_bytes(*voice_write)
        payload = activate(config)
    except Exception:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        for directory in reversed(directories):
            with suppress(OSError):
                directory.rmdir()
        with suppress(Exception):
            activate(active)
        for path, raw in original.items():
            if raw is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write_bytes(path, raw)
        raise
    handled_members = persona_members(handled) | {VOICE_MEMBER}
    skipped = sum(
        (is_backup_doc_path(name) and not is_restorable_guide(name))
        or (is_backup_meta_member(name) and name not in handled_members)
        for name in entries
    ) - len(meta_restores)
    return {
        **payload, "restored_files": sum(is_restorable_guide(name) for name in entries),
        "added_files": len(planned), "restored_chats": len(chats), "restored_meta": len(meta_restores),
        "skipped_review_required": skipped, "restored_agents": len(persona_writes),
        "skipped_agent_voices": skipped_voices,
    }
