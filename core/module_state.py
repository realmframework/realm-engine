"""Shared runtime admission for built-in opt-in modules."""

import re
from pathlib import Path

from fastapi import HTTPException

from core import policy
from core.json_store import load_model_json, save_model_json, store_lock
from core.module_contracts import ModulePreference, ModulesState
from core.module_registry import (
    MODULE_CATALOG,
    MODULE_MAP,
    detect_legacy_enabled_modules,
)
from core.runtime import data_root

MODULES_FILENAME = "modules.json"
AGENT_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_READ_LIMIT = 64 * 1024


def normalize_modules(state: ModulesState) -> ModulesState:
    preferences: dict[str, ModulePreference] = {}
    for module in MODULE_CATALOG:
        saved = state.modules.get(module.id, ModulePreference())
        preferences[module.id] = ModulePreference(
            enabled=saved.enabled and module.status == "ready",
            bound_agent_id=saved.bound_agent_id if AGENT_SLUG_RE.fullmatch(saved.bound_agent_id) else "",
        )
    return ModulesState(schema_version=1, modules=preferences)


def load_modules_state(root: Path, *, preserve_corrupt: bool = False) -> ModulesState:
    path = root / MODULES_FILENAME

    def default() -> ModulesState:
        if path.exists():
            # Only a profile that predates module preferences gets legacy discovery.
            return ModulesState()
        return ModulesState(modules={key: ModulePreference(enabled=True) for key in detect_legacy_enabled_modules(root)})

    with store_lock(path):
        if path.is_symlink():
            raise ValueError("Module preferences cannot be a symbolic link")
        if preserve_corrupt:
            state = load_model_json(path, ModulesState, default)
        else:
            try:
                with path.open("rb") as handle:
                    raw = handle.read(_READ_LIMIT + 1)
                state = ModulesState.model_validate_json(raw) if len(raw) <= _READ_LIMIT else ModulesState()
            except FileNotFoundError:
                state = default()
            except (OSError, ValueError):
                state = ModulesState()
        return normalize_modules(state)


def preserve_module_preferences(root: Path) -> None:
    """Record existing choices before imported data can look like legacy activation."""
    path = root / MODULES_FILENAME
    with store_lock(path):
        if not path.exists() and not path.is_symlink():
            save_model_json(load_modules_state(root), path, ModulesState)


def is_module_enabled(root: Path, module_id: str) -> bool:
    manifest = MODULE_MAP.get(module_id)
    if manifest is None or manifest.status != "ready" or policy.is_module_policy_disabled(module_id, root):
        return False
    try:
        return load_modules_state(root).modules[module_id].enabled
    except ValueError:
        return False


def require_module_enabled(module_id: str, root: Path | None) -> None:
    if not is_module_enabled(root or data_root(), module_id):
        raise HTTPException(status_code=403, detail="Enable this module in Modules Hub before starting new work.")
