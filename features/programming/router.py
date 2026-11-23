"""Local-only FastAPI router for REALM v2.0 Autonomy Engine & Programming Studio."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from core import autonomy
from core import programming_contracts as pc
from features.programming import service


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str], get_cwd: Callable[[], Path]) -> APIRouter:
    router = APIRouter(tags=["programming", "autonomy"])

    @router.get("/api/autonomy")
    def get_autonomy() -> dict[str, object]:
        try:
            return autonomy.get_autonomy_overview(get_root())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/autonomy/patch")
    def post_autonomy_patch(payload: pc.AutonomyPatchRequest) -> dict[str, object]:
        try:
            return autonomy.apply_autonomy_patch(
                get_root(), scope=payload.scope, new_ceiling=payload.new_ceiling,
                evidence=payload.evidence, note=payload.note,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/programming")
    def get_programming() -> dict[str, object]:
        try:
            return service.get_overview(get_root(), get_area(), get_cwd())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/programming/run")
    def post_run(payload: pc.RunPresetRequest) -> object:
        try:
            res = service.run_preset(get_root(), get_area(), get_cwd(), payload)
            if res.get("needs_approval"):
                return JSONResponse(status_code=202, content=res)
            return res
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/programming/commit")
    def post_commit(payload: pc.GitCommitRequest) -> object:
        try:
            res = service.commit_changes(get_root(), get_area(), get_cwd(), payload)
            if res.get("needs_approval"):
                return JSONResponse(status_code=202, content=res)
            return res
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/programming/decisions")
    def post_decision(payload: pc.DecisionCreateRequest) -> dict[str, object]:
        try:
            return service.record_decision(get_root(), get_area(), get_cwd(), payload)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/programming/spec-handoff/{req_id}")
    def get_handoff(req_id: str) -> dict[str, str]:
        try:
            return service.build_spec_handoff(get_root(), get_area(), req_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
