"""Durable provider inventory and independent model visibility preferences."""

import hashlib
import json
from pathlib import Path
from typing import TypedDict

from core.contained_io import read_contained_file
from core.contracts import ProviderName, WorkspaceConfig
from core.db import atomic_write_text

MAX_MODELS = 1024
MAX_MODEL_ID = 256
_MAX_FILE_BYTES = 2 * 1024 * 1024


class Catalog(TypedDict):
    scope: str
    checked_at: int
    models: list[str]
    choices: dict[str, bool]


class CatalogModel(TypedDict):
    id: str
    enabled: bool
    available: bool


class CatalogView(TypedDict):
    checked_at: int
    models: list[CatalogModel]


def catalog_scope(endpoint: str, key: str) -> str:
    """Keep inventories isolated across endpoints and accounts without storing their credentials."""
    return hashlib.sha256(json.dumps([endpoint, key]).encode()).hexdigest()


def valid_model_id(value: object) -> bool:
    return isinstance(value, str) and 0 < len(value) <= MAX_MODEL_ID and value.isprintable()


def _path(provider: ProviderName) -> Path:
    return Path(f".model-catalog-{provider}.json")


def read_catalog(root: Path, provider: ProviderName, scope: str) -> Catalog:
    empty: Catalog = {"scope": scope, "checked_at": 0, "models": [], "choices": {}}
    try:
        raw = json.loads(read_contained_file(root.absolute(), _path(provider), _MAX_FILE_BYTES))
    except (OSError, ValueError, RecursionError):
        return empty
    if not isinstance(raw, dict) or raw.get("scope") != scope:
        return empty
    models, choices, checked = raw.get("models"), raw.get("choices"), raw.get("checked_at")
    return {
        "scope": scope,
        "checked_at": checked if type(checked) is int and 0 < checked < 10**10 else 0,
        "models": [m for m in models[:MAX_MODELS] if valid_model_id(m)] if isinstance(models, list) else [],
        "choices": {m: v for m, v in choices.items() if valid_model_id(m) and isinstance(v, bool)}
        if isinstance(choices, dict) and len(choices) <= MAX_MODELS * 2 else {},
    }


def write_catalog(root: Path, provider: ProviderName, catalog: Catalog) -> None:
    atomic_write_text(root / _path(provider), json.dumps(catalog, ensure_ascii=False), mode=0o600)


def catalog_view(
    provider: ProviderName, catalog: Catalog, config: WorkspaceConfig, models: list[str], fallback: str = "",
) -> CatalogView:
    choices = catalog["choices"]
    preferred = config.preferred_model if config.preferred_provider == provider else ""
    available = set(models)
    rows: list[CatalogModel] = []
    retained = {m for m, enabled in choices.items() if enabled} | ({preferred} if preferred else set())
    current = models if provider == "builtin" else sorted(available, key=str.casefold)
    for model in [*current, *sorted(retained - available, key=str.casefold)]:
        if config.strict_local_only and provider == "ollama" and "cloud" in model.lower():
            continue
        default = provider in {"builtin", "ollama"} or model in {preferred, fallback}
        rows.append({"id": model, "enabled": choices.get(model, default), "available": model in available})
    return {"checked_at": catalog["checked_at"], "models": rows}
