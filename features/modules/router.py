"""Local-only FastAPI router for the REALM self-contained Modules Hub."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException

from core.module_contracts import ModulesPresetRequest, ModuleUpdateRequest
from features.modules import service


def build_router(get_root: Callable[[], Path]) -> APIRouter:
    router = APIRouter(prefix="/api/modules", tags=["modules"])

    @router.get("")
    def get_modules() -> dict[str, object]:
        try:
            return service.build_modules_payload(get_root())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/{module_id}")
    def patch_module(module_id: str, payload: ModuleUpdateRequest) -> dict[str, object]:
        try:
            return service.update_module(
                get_root(),
                module_id,
                enabled=payload.enabled,
                bound_agent_id=payload.bound_agent_id,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/preset")
    def post_preset(payload: ModulesPresetRequest) -> dict[str, object]:
        try:
            return service.apply_modules_preset(get_root(), payload.enabled_ids)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
