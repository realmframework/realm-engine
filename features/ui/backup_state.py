"""Validate portable settings and chat history without importing keys or loosening policy."""

import json
import math
from pathlib import Path

from fastapi import HTTPException

from core.contracts import ChatSession, SavedTheme, WorkspaceConfig
from core.theme_catalog import BUILTIN_THEME_MAP, BUILTIN_THEMES
from core.visual_identity import THEME_ALIASES
from features.ui.backup_archive import bounded_bytes, member_path

_PORTABLE_APPEARANCE = {
    "app_title", "hero_greeting", "search_placeholder", "theme_mode", "theme_accent", "theme_glow",
    "ambient_effects", "atmosphere_override", "surface_override", "sync_agent_palette", "sync_terminal_theme", "language", "reading_font",
    "reading_scale", "reading_width", "high_contrast_focus", "reduce_motion",
}
_TELEMETRY_NUM_KEYS = frozenset({"prompt_tokens", "completion_tokens", "cache_read_tokens", "duration_ms", "tokens_per_sec", "browser_steps"})
_TELEMETRY_STR_KEYS = frozenset({"model", "provider", "agent_name", "mode"})


def sanitize_telemetry(raw: dict[str, object]) -> dict[str, object]:
    """Keep only bounded primitive telemetry fields to prevent stored HTML/script injection on restore."""
    clean: dict[str, object] = {}
    for key, val in raw.items():
        if key in _TELEMETRY_NUM_KEYS and isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val) and val >= 0:
            clean[key] = round(val, 2) if isinstance(val, float) else int(val)
        elif key in _TELEMETRY_STR_KEYS and isinstance(val, str):
            text = "".join(ch for ch in val if ord(ch) >= 32 and ch not in "<>").strip()[:120]
            if text:
                clean[key] = text
    return clean


def _merge_excluded_subfolders(active: WorkspaceConfig, incoming: WorkspaceConfig) -> dict[str, list[str]]:
    merged = {area: list(items) for area, items in active.excluded_subfolders.items()}
    dest_area = active.knowledge_dir
    if not dest_area:
        return merged
    extra: list[str] = []
    for source_area in dict.fromkeys(a for a in (incoming.knowledge_dir, dest_area) if a):
        for raw in incoming.excluded_subfolders.get(source_area, []):
            rel = raw.strip().replace("\\", "/").strip("/")
            if not rel:
                continue
            member_path(rel + "/guide.md")
            extra.append(rel)
    if combined := sorted(set(merged.get(dest_area, [])) | set(extra)):
        merged[dest_area] = combined
    return merged

def parse_chats(raw: bytes) -> list[ChatSession]:
    items = json.loads(raw)
    if not isinstance(items, list):
        raise TypeError("Backup chats must be a list")
    chats = [ChatSession.model_validate(item) for item in items]
    if len({chat.chat_id for chat in chats}) != len(chats):
        raise ValueError("Duplicate conversation IDs")
    return chats


def current_chats(path: Path) -> list[ChatSession]:
    if path.is_symlink():
        raise ValueError("Chat storage cannot be a symbolic link")
    return parse_chats(bounded_bytes(path)) if path.exists() else []


def portable_chat(chat: ChatSession, target: Path, area: str) -> ChatSession:
    for scope in [chat, *chat.turns]:
        if scope.doc_id is not None:
            member_path(scope.doc_id + ".md")
        if scope.subfolder:
            member_path(scope.subfolder + "/guide.md")
    turns = []
    for turn in chat.turns:
        results = []
        for result in turn.results:
            doc_id = result.chunk.doc_id or Path(result.chunk.file_path).stem
            relative = member_path(doc_id + ".md")
            chunk = result.chunk.model_copy(update={"doc_id": doc_id, "file_path": str(target / str(relative))})
            results.append(result.model_copy(update={"chunk": chunk}))
        turns.append(turn.model_copy(update={"results": results, "telemetry": sanitize_telemetry(turn.telemetry)}))
    return chat.model_copy(update={"area": area, "active_dirs": [area] if chat.active_dirs else [], "turns": turns})


def merge_themes(active: list[SavedTheme], incoming: list[SavedTheme]) -> list[SavedTheme]:
    themes = {theme.id: theme for theme in active}
    names = {theme.name.strip().casefold() for theme in active}
    reserved_names = {name.casefold() for _, name, _, _ in BUILTIN_THEMES} | {"custom"}
    for theme in incoming:
        name = theme.name.strip().casefold()
        if not name or name in reserved_names or theme.id in BUILTIN_THEME_MAP or theme.id in THEME_ALIASES:
            raise ValueError("A backed-up theme uses a reserved name or ID.")
        if themes.get(theme.id) == theme:
            continue
        if theme.id in themes or name in names:
            raise HTTPException(status_code=409, detail="A named theme conflicts with a theme in this profile. Resolve it in Appearance or restore into a fresh profile.")
        themes[theme.id] = theme
        names.add(name)
    return list(themes.values())


def restored_state(entries: dict[str, bytes], active: WorkspaceConfig, target: Path, chat_path: Path) -> tuple[WorkspaceConfig, list[ChatSession]]:
    incoming = WorkspaceConfig.model_validate_json(entries["workspace.json"]) if "workspace.json" in entries else active
    strict = active.strict_local_only or incoming.strict_local_only
    themes = merge_themes(active.custom_themes, incoming.custom_themes)
    selection = incoming.theme_selection if incoming is active or "theme_selection" in incoming.model_fields_set else active.theme_selection
    if selection and selection not in BUILTIN_THEME_MAP and all(t.id != selection for t in themes):
        selection = active.theme_selection
    config = active.model_copy(update={
        **incoming.model_dump(include=_PORTABLE_APPEARANCE),
        "custom_themes": themes, "theme_selection": selection, "strict_local_only": strict,
        "excluded_subfolders": _merge_excluded_subfolders(active, incoming),
        "anonymize_uploads": active.anonymize_uploads or incoming.anonymize_uploads,
        "daily_cloud_request_limit": min(active.daily_cloud_request_limit, incoming.daily_cloud_request_limit),
        "daily_budget_usd_limit": min(active.daily_budget_usd_limit, incoming.daily_budget_usd_limit),
        "run_mode": "local" if strict and active.run_mode == "cloud" else active.run_mode,
        "web_search_enabled": active.web_search_enabled and incoming.web_search_enabled,
    })
    chats = {chat.chat_id: chat for chat in current_chats(chat_path)}
    for raw_chat in parse_chats(entries.get("chats.json", b"[]")):
        chat = portable_chat(raw_chat, target, active.knowledge_dir)
        if chat.chat_id in chats and chats[chat.chat_id] != chat:
            raise HTTPException(status_code=409, detail="A saved chat differs. Restore into a new workspace to keep both versions.")
        chats[chat.chat_id] = chat
    return config, list(chats.values())
