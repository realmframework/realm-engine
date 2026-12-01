"""API routes for System One Decision Models (config, status & live test evaluation)."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from pydantic import Field

from core import decision_models
from core.contracts import StrictModel, WorkspaceConfig


class DecisionConfigBody(StrictModel):
    provider: str = Field(..., min_length=2, max_length=32)
    model: str = Field(default="", max_length=120)


class DecisionEvalBody(StrictModel):
    state: str = Field(..., min_length=1, max_length=16000)
    instructions: str = Field(..., min_length=1, max_length=1200)
    kind: str = Field(default="yes_no", max_length=16)
    options: list[str] = Field(default_factory=list, max_length=64)
    match_value: str = Field(default="", max_length=120)
    provider: str = Field(default="", max_length=32)
    model: str = Field(default="", max_length=120)


def build_router(get_config: Callable[[], WorkspaceConfig], cloud_guard: Callable[[str, str, str], None]) -> APIRouter:
    router = APIRouter(prefix="/api/decisions", tags=["decisions"])

    @router.get("/status")
    async def get_status() -> dict[str, object]:
        return await run_in_threadpool(decision_models.decision_status, get_config().strict_local_only)

    @router.post("/config")
    async def save_config(body: DecisionConfigBody) -> dict[str, object]:
        try:
            cfg = await run_in_threadpool(decision_models.save_decision_config, body.provider, body.model)
            st = await run_in_threadpool(decision_models.decision_status, get_config().strict_local_only)
            return {"ok": True, "config": cfg, "status": st}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/evaluate")
    async def evaluate_decision(body: DecisionEvalBody) -> dict[str, object]:
        try:
            return await run_in_threadpool(
                decision_models.run_decision,
                body.state,
                body.instructions,
                kind=body.kind,
                options=body.options,
                match_value=body.match_value,
                provider=body.provider,
                model=body.model,
                strict_local_only=get_config().strict_local_only,
                admit_cloud=cloud_guard,
            )
        except ValueError as exc:
            status = 403 if "Local-Only Privacy Lock" in str(exc) else 400
            raise HTTPException(status_code=status, detail=str(exc)) from exc
        except HTTPException:
            raise
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Decision endpoint unreachable: {str(exc)[:140]}") from exc

    return router
