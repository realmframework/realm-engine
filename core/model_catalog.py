"""Durable provider inventory and independent model visibility preferences."""

import hashlib
import json
from pathlib import Path
from typing import NotRequired, TypedDict

from core.contained_io import read_contained_file
from core.contracts import ProviderName, WorkspaceConfig
from core.db import atomic_write_bytes
from core.model_catalog_metadata import (
    DiscoveredCatalog,
    ModelDetails,
    can_use_for_chat,
    clean_details,
    model_id_date,
    special_model_kind,
)
from core.model_catalog_reference import (
    PRICES_CHECKED,
    PRICING_PAGES,
    reference_details,
    today_utc,
)

MAX_MODELS = 1024
MAX_MODEL_ID = 256
_MAX_FILE_BYTES = 2 * 1024 * 1024


class Catalog(DiscoveredCatalog):
    scope: str
    checked_at: int
    choices: dict[str, bool]


class CatalogModel(TypedDict):
    id: str
    enabled: bool
    available: bool
    details: NotRequired[ModelDetails]


class CatalogView(TypedDict):
    checked_at: int
    models: list[CatalogModel]
    pricing_url: NotRequired[str]
    reference_date: NotRequired[str]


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
    ids = [m for m in models[:MAX_MODELS] if valid_model_id(m)] if isinstance(models, list) else []
    metadata = raw.get("details")
    loaded: Catalog = {
        "scope": scope,
        "checked_at": checked if type(checked) is int and 0 < checked < 10**10 else 0,
        "models": ids,
        "choices": {m: v for m, v in choices.items() if valid_model_id(m) and isinstance(v, bool)}
        if isinstance(choices, dict) and len(choices) <= MAX_MODELS * 2 else {},
    }
    if isinstance(metadata, dict):
        loaded["details"] = {m: clean_details(metadata.get(m)) for m in ids if m in metadata}
    return loaded


def write_catalog(root: Path, provider: ProviderName, catalog: Catalog) -> None:
    data = json.dumps(catalog, ensure_ascii=False).encode()
    if len(data) > _MAX_FILE_BYTES:
        raise ValueError("Model catalog is too large")
    atomic_write_bytes(root / _path(provider), data, mode=0o600)


def catalog_view(
    provider: ProviderName, catalog: Catalog, config: WorkspaceConfig, models: list[str], fallback: str = "",
) -> CatalogView:
    choices = catalog["choices"]
    preferred = config.preferred_model if config.preferred_provider == provider else ""
    available = set(models)
    rows: list[CatalogModel] = []
    retained = {m for m, enabled in choices.items() if enabled} | ({preferred} if preferred else set())
    metadata = catalog.get("details", {})
    today = today_utc()
    current = list(dict.fromkeys(models))
    for model in [*current, *sorted(retained - available, key=str.casefold)]:
        if config.strict_local_only and provider == "ollama" and "cloud" in model.lower():
            continue
        details = reference_details(provider, model, today)
        details.update(metadata.get(model, {}))
        if "kind" not in details:
            kind = "chat" if provider == "builtin" else special_model_kind(model)
            if kind:
                details["kind"] = kind
        if "date" not in details and (date_hint := model_id_date(model)):
            details["date"] = date_hint
        default = provider in {"builtin", "ollama"} or model in {preferred, fallback}
        row: CatalogModel = {
            "id": model, "enabled": can_use_for_chat(details) and choices.get(model, default),
            "available": model in available,
        }
        if details:
            row["details"] = details
        rows.append(row)
    # Stable sort keeps the provider's order when neither model supplies a date.
    if provider != "builtin":
        rows.sort(key=lambda row: row.get("details", {}).get("date", ""), reverse=True)
    result: CatalogView = {"checked_at": catalog["checked_at"], "models": rows}
    if provider in PRICING_PAGES:
        result["pricing_url"] = PRICING_PAGES[provider]
    if any(row.get("details", {}).get("reference") for row in rows):
        result["reference_date"] = PRICES_CHECKED
    return result
