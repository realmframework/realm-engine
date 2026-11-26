"""Refresh bounded provider inventories without using a picker as a network trigger."""

import time
from collections.abc import Awaitable, Callable
from pathlib import Path

import httpx

from core.ai_stream import is_local_policy_satisfied
from core.contracts import ProviderName, WorkspaceConfig
from core.custom_endpoint import resolve_custom_settings
from core.local_ai_paths import list_installed_builtin_models
from core.model_catalog import (
    CatalogView,
    catalog_scope,
    catalog_view,
    read_catalog,
    valid_model_id,
    write_catalog,
)
from core.model_catalog_metadata import DiscoveredCatalog
from core.runtime import is_loopback_url
from core.secrets import get_api_key
from features.ui import workspace

Target = Callable[[str, str, str], tuple[str, dict[str, str]] | None]
Fetch = Callable[[ProviderName, str, dict[str, str]], Awaitable[DiscoveredCatalog]]
_ACTIVE: set[ProviderName] = set()
_ATTEMPTS: dict[ProviderName, tuple[Path, str, float]] = {}
_DAY = 24 * 60 * 60


def allowed(config: WorkspaceConfig, provider: ProviderName) -> bool:
    return is_local_policy_satisfied(config, provider)


def identity(
    config: WorkspaceConfig, provider: ProviderName, target: Target,
) -> tuple[str, str, dict[str, str], str]:
    if provider == "builtin":
        return "builtin", "", {}, ""
    base, fallback = resolve_custom_settings(config.custom_base_url, config.custom_model) if provider == "custom" else ("", "")
    key = (get_api_key(provider) or "") if provider != "ollama" else ""
    destination = None
    if provider in {"ollama", "custom"} or key:
        try:
            destination = target(provider, key, base)
        except ValueError:
            pass
    url, headers = destination or ("", {})
    return catalog_scope(url, key), url, headers, fallback if url and valid_model_id(fallback) else ""


def view(root: Path, config: WorkspaceConfig, provider: ProviderName, target: Target) -> CatalogView:
    scope, url, _, fallback = identity(config, provider, target)
    saved = read_catalog(root, provider, scope)
    models = list_installed_builtin_models(root) if provider == "builtin" else (saved["models"] if url else [])
    if fallback and not saved["checked_at"]:
        # A gateway may expose chat completions without a model inventory.
        models = [fallback]
    return catalog_view(provider, saved, config, models, fallback)


async def refresh(
    root: Path, config: Callable[[], WorkspaceConfig], provider: ProviderName, target: Target, fetch: Fetch,
    *, manual: bool = False,
) -> str:
    with workspace.STATE_LOCK:
        before = config()
        if not allowed(before, provider):
            return "blocked"
        if provider == "builtin":
            return "updated"
        scope, url, headers, _ = identity(before, provider, target)
        if not url:
            return "unconfigured"
        saved = read_catalog(root, provider, scope)
        if not manual:
            # Do not contact a new custom destination in the background before an explicit check.
            if provider == "custom" and not saved["checked_at"] and (headers or not is_loopback_url(url)):
                return "unchecked"
            interval = 300 if provider == "ollama" and is_loopback_url(url) else _DAY
            if "details" in saved and 0 <= time.time() - saved["checked_at"] < interval:
                return "recent"
        if provider in _ACTIVE:
            return "busy"
        attempt = _ATTEMPTS.get(provider)
        retry_after = 5 if manual else (60 if provider == "ollama" and is_loopback_url(url) else 3600)
        if attempt and attempt[:2] == (root, scope) and time.monotonic() - attempt[2] < retry_after:
            return "recent"
        _ACTIVE.add(provider)
        _ATTEMPTS[provider] = (root, scope, time.monotonic())
    try:
        discovered = await fetch(provider, url, headers)
        with workspace.STATE_LOCK:
            current = config()
            if workspace.REPO_ROOT != root or not allowed(current, provider) or identity(current, provider, target)[0] != scope:
                return "changed"
            saved = read_catalog(root, provider, scope)
            saved["models"] = discovered["models"]
            saved["details"] = discovered.get("details", {})
            saved["checked_at"] = int(time.time())
            write_catalog(root, provider, saved)
        return "updated"
    except httpx.HTTPStatusError as exc:
        return {401: "unauthorized", 403: "unauthorized", 404: "unsupported", 405: "unsupported"}.get(exc.response.status_code, "failed")
    except (httpx.HTTPError, OSError, ValueError, RecursionError):
        return "failed"
    finally:
        with workspace.STATE_LOCK:
            _ACTIVE.discard(provider)
