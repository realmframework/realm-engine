"""Local-only FastAPI sub-router for per-workspace open tabs persistence."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from core.workspace_session import (
    WorkspaceSessionPayload,
    load_workspace_session,
    save_workspace_session,
)


def build_router() -> APIRouter:
    router = APIRouter(prefix="/api/workspace/session", tags=["workspace-session"])

    @router.get("")
    def get_session(scope: str = "global") -> dict[str, object]:
        try:
            return load_workspace_session(scope).model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("")
    def put_session(payload: WorkspaceSessionPayload) -> dict[str, object]:
        try:
            return save_workspace_session(payload).model_dump()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
