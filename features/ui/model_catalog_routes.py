"""Desktop model catalog read, deliberate refresh, and picker visibility controls."""

from collections.abc import Awaitable, Callable
from typing import Annotated, get_args

from fastapi import APIRouter, Body, HTTPException, Query, Request
from pydantic import StrictBool

from core.contracts import ProviderName, WorkspaceConfig
from core.model_catalog import (
    MAX_MODEL_ID,
    MAX_MODELS,
    CatalogView,
    read_catalog,
    valid_model_id,
    write_catalog,
)
from core.model_catalog_metadata import can_use_for_chat
from features.ui import model_catalog_refresh as service
from features.ui import workspace
from features.ui.privacy import require_local


def build_catalog(
    config: Callable[[], WorkspaceConfig], target: service.Target, fetch: service.Fetch,
) -> tuple[APIRouter, Callable[[], Awaitable[None]]]:
    router = APIRouter()
    providers: tuple[ProviderName, ...] = get_args(ProviderName)

    @router.get("/api/model-catalog")
    def get_catalog(request: Request, provider: ProviderName | None = None) -> dict[ProviderName, CatalogView]:
        with workspace.STATE_LOCK:
            active = config()
            workspace.require_area(request, active)
            if provider is not None:
                require_local(active, provider)
                return {provider: service.view(workspace.REPO_ROOT, active, provider, target)}
            entries: dict[ProviderName, CatalogView] = {}
            for p in providers:
                if service.allowed(active, p):
                    entry = service.view(workspace.REPO_ROOT, active, p, target)
                    entries[p] = {
                        "checked_at": entry["checked_at"],
                        "models": [
                            {"id": row["id"], "available": True, "enabled": True}
                            for row in entry["models"] if row["enabled"] and row["available"]
                        ],
                    }
            return entries

    @router.post("/api/model-catalog/refresh")
    async def refresh_catalog(request: Request, provider: ProviderName) -> dict[str, object]:
        with workspace.STATE_LOCK:
            active = config()
            workspace.require_area(request, active)
            require_local(active, provider)
        status = await service.refresh(workspace.REPO_ROOT, config, provider, target, fetch, manual=True)
        with workspace.STATE_LOCK:
            active = config()
            workspace.require_area(request, active)
            require_local(active, provider)
            return {"status": status, **service.view(workspace.REPO_ROOT, active, provider, target)}

    @router.patch("/api/model-catalog")
    def set_visibility(
        request: Request, provider: ProviderName, model: Annotated[str, Query(max_length=MAX_MODEL_ID)],
        enabled: Annotated[StrictBool, Body(embed=True)],
    ) -> CatalogView:
        with workspace.STATE_LOCK:
            active = config()
            workspace.require_area(request, active)
            require_local(active, provider)
            root = workspace.REPO_ROOT
            scope = service.identity(active, provider, target)[0]
            catalog = read_catalog(root, provider, scope)
            rows = service.view(root, active, provider, target)["models"]
            row = next((row for row in rows if row["id"] == model), None)
            if not valid_model_id(model) or row is None or (enabled and not row["available"]):
                raise HTTPException(404, "This model is no longer available from this provider.")
            if enabled and not can_use_for_chat(row.get("details", {})):
                raise HTTPException(422, "This model is for a different task and cannot be used in the chat picker.")
            if len(catalog["choices"]) >= MAX_MODELS * 2 and model not in catalog["choices"]:
                catalog["choices"] = {m: v for m, v in catalog["choices"].items() if m in catalog["models"]}
            catalog["choices"][model] = enabled
            try:
                write_catalog(root, provider, catalog)
            except (OSError, ValueError) as exc:
                raise HTTPException(503, "Model visibility could not be saved.") from exc
            return service.view(root, active, provider, target)

    async def tick() -> None:
        for provider in providers:
            if provider != "builtin":
                await service.refresh(workspace.REPO_ROOT, config, provider, target, fetch)

    return router, tick
