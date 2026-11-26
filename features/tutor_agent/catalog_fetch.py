"""Read provider model metadata without buffering unbounded or redirected responses."""

import asyncio
import json
from datetime import UTC, datetime

import httpx

from core.contracts import ProviderName
from core.http_body import aiter_raw, identity_headers
from core.model_catalog import MAX_MODELS, valid_model_id
from core.model_catalog_metadata import (
    DiscoveredCatalog,
    ModelDetails,
    provider_details,
)

_MAX_BYTES = 1024 * 1024


def _available(provider: ProviderName, item: dict[str, object]) -> bool:
    lifecycle = item.get("lifecycle")
    if lifecycle in ("deprecated", "retired") or item.get("deprecated") is True:
        return False
    date = item.get("shutdown_date" if provider == "openai" else "deprecation")
    if isinstance(date, str) and date:
        try:
            return datetime.fromisoformat(date).date() > datetime.now(UTC).date()
        except ValueError:
            pass
    return True


async def fetch_catalog_models(provider: ProviderName, url: str, headers: dict[str, str]) -> DiscoveredCatalog:
    is_ollama = provider == "ollama"
    models: dict[str, ModelDetails] = {}
    remaining = _MAX_BYTES
    params: dict[str, str] = {"limit": "100"} if provider == "anthropic" else {}
    async with asyncio.timeout(8), httpx.AsyncClient(trust_env=False, follow_redirects=False) as client:
        for _ in range(6):
            async with client.stream("GET", url, headers=identity_headers(headers), params=params or None) as response:
                response.raise_for_status()
                body = bytearray()
                async for chunk in aiter_raw(response):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError("Model inventory exceeds size limit")
                    body.extend(chunk)
            raw = json.loads(body)
            items = raw.get("models" if is_ollama else "data") if isinstance(raw, dict) else None
            if not isinstance(items, list) or len(items) > MAX_MODELS:
                raise ValueError("Invalid provider model inventory")
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError("Invalid provider model")
                model = item.get("name" if is_ollama else "id")
                if not isinstance(model, str) or not valid_model_id(model):
                    raise ValueError("Invalid provider model ID")
                model_id = model.removeprefix("models/").strip()
                if valid_model_id(model_id) and _available(provider, item):
                    models[model_id] = provider_details(provider, model_id, item)
            if len(models) > MAX_MODELS:
                raise ValueError("Too many provider models")
            if not raw.get("has_more"):
                return {"models": list(models), "details": {model: meta for model, meta in models.items() if meta}}
            cursor = raw.get("last_id")
            if provider != "anthropic" or not isinstance(cursor, str) or not valid_model_id(cursor) or cursor == params.get("after_id"):
                break
            params["after_id"] = cursor
    raise ValueError("Incomplete provider model inventory")
