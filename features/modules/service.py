"""Pure-function local persistence and state orchestration for REALM Modules."""

from __future__ import annotations

import re
import threading
from pathlib import Path

from core import policy
from core.json_store import load_model_json, save_model_json
from core.module_contracts import ModulePreference, ModulesState
from core.module_registry import (
    CORE_CAPABILITIES,
    MODULE_CATALOG,
    MODULE_MAP,
    READY_MODULE_IDS,
    detect_legacy_enabled_modules,
)

_LOCK = threading.RLock()
_AGENT_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
MODULES_FILENAME = "modules.json"


def _sanitize_agent_id(raw: str | None) -> str:
    clean = str(raw or "").strip().lower()
    if not clean or clean == "auto":
        return ""
    if not _AGENT_SLUG_RE.fullmatch(clean):
        raise ValueError("Invalid agent identifier")
    return clean


def _default_state(root: Path) -> ModulesState:
    legacy = detect_legacy_enabled_modules(root)
    return ModulesState(modules={m.id: ModulePreference(enabled=(m.status == "ready" and m.id in legacy)) for m in MODULE_CATALOG})


def _normalize_state(raw_state: ModulesState) -> ModulesState:
    merged: dict[str, ModulePreference] = {}
    for m in MODULE_CATALOG:
        cur = raw_state.modules.get(m.id)
        if cur is None:
            merged[m.id] = ModulePreference()
        else:
            agent = cur.bound_agent_id if _AGENT_SLUG_RE.fullmatch(cur.bound_agent_id) else ""
            merged[m.id] = ModulePreference(enabled=bool(cur.enabled) if m.status == "ready" else False, bound_agent_id=agent)
    return ModulesState(schema_version=1, modules=merged)


def load_modules_state(root: Path) -> ModulesState:
    """Load modules.json safely, falling back to Lean Core + legacy-data auto-detection."""
    with _LOCK:
        path = root / MODULES_FILENAME
        return _normalize_state(load_model_json(path, ModulesState, lambda: _default_state(root)))


def _save_state(root: Path, state: ModulesState) -> ModulesState:
    normalized = _normalize_state(state)
    return save_model_json(normalized, root / MODULES_FILENAME, ModulesState)


def build_modules_payload(root: Path, state: ModulesState | None = None) -> dict[str, object]:
    """Return full Modules Hub catalog merged with live toggle & agent-binding state."""
    current = state if state is not None else load_modules_state(root)
    entries, enabled_ids = [], []
    for manifest in MODULE_CATALOG:
        pref = current.modules.get(manifest.id, ModulePreference())
        locked_off = policy.is_module_policy_disabled(manifest.id, root)
        is_on = manifest.status == "ready" and pref.enabled and not locked_off
        if is_on:
            enabled_ids.append(manifest.id)
        entries.append({**manifest.model_dump(), "enabled": is_on, "policy_locked": locked_off, "bound_agent_id": pref.bound_agent_id})
    return {
        "core": [c.model_dump() for c in CORE_CAPABILITIES],
        "modules": entries,
        "enabled_ids": enabled_ids,
        "ready_ids": list(READY_MODULE_IDS),
        "active_count": len(enabled_ids),
        "ready_count": len(READY_MODULE_IDS),
    }


def update_module(root: Path, module_id: str, *, enabled: bool | None = None, bound_agent_id: str | None = None) -> dict[str, object]:
    """Enable/disable a module or update its bound REALM agent atomically without touching user data."""
    manifest = MODULE_MAP.get(module_id)
    if manifest is None:
        raise KeyError(f"Unknown module: {module_id}")
    if enabled is True and manifest.status != "ready":
        raise ValueError(f"Module '{manifest.name}' is planned for a future phase and cannot be enabled yet")
    if enabled is True and policy.is_module_policy_disabled(module_id, root):
        raise PermissionError(f"Module '{manifest.name}' is disabled by your organization policy.")
    with _LOCK:
        state = load_modules_state(root)
        cur = state.modules.get(module_id, ModulePreference())
        next_enabled = cur.enabled if enabled is None else (bool(enabled) and manifest.status == "ready")
        next_agent = cur.bound_agent_id if bound_agent_id is None else _sanitize_agent_id(bound_agent_id)
        state.modules[module_id] = ModulePreference(enabled=next_enabled, bound_agent_id=next_agent)
        return build_modules_payload(root, _save_state(root, state))


def apply_modules_preset(root: Path, enabled_ids: list[str]) -> dict[str, object]:
    """Bulk-enable an exact allowlisted set of ready modules while preserving agent bindings."""
    wanted: set[str] = set()
    for mid in enabled_ids:
        manifest = MODULE_MAP.get(mid)
        if manifest is None:
            raise KeyError(f"Unknown module: {mid}")
        if manifest.status != "ready":
            raise ValueError(f"Module '{manifest.name}' is not available yet")
        wanted.add(mid)
    with _LOCK:
        state = load_modules_state(root)
        for manifest in MODULE_CATALOG:
            cur = state.modules.get(manifest.id, ModulePreference())
            allow_on = manifest.id in wanted and not policy.is_module_policy_disabled(manifest.id, root)
            state.modules[manifest.id] = ModulePreference(enabled=allow_on, bound_agent_id=cur.bound_agent_id)
        return build_modules_payload(root, _save_state(root, state))


def is_module_enabled(root: Path, module_id: str) -> bool:
    """Check whether a ready module is currently enabled."""
    manifest = MODULE_MAP.get(module_id)
    if manifest is None or manifest.status != "ready" or policy.is_module_policy_disabled(module_id, root):
        return False
    return bool(load_modules_state(root).modules.get(module_id, ModulePreference()).enabled)
