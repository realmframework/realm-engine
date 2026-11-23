"""Local-only FastAPI router for Living Memory (USER.md / MEMORY.md), Curation & Heartbeat."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException

from core.memory_contracts import (
    DailyAppendRequest,
    HeartbeatConfigPatch,
    MemoryConfigPatch,
    MemoryDocUpdate,
    MemoryProposalCreate,
)
from features.memory import heartbeat, service


def build_router(
    get_root: Callable[[], Path],
    get_area: Callable[[], str],
    is_work_enabled: Callable[[], bool],
    is_health_enabled: Callable[[], bool] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/memory", tags=["memory"])
    health_on = is_health_enabled or (lambda: False)

    @router.get("")
    def get_overview() -> dict[str, object]:
        try:
            return service.get_memory_overview(get_root(), get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/user")
    def put_user(payload: MemoryDocUpdate) -> dict[str, object]:
        try:
            return service.save_user_memory(get_root(), payload.content, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/workspace")
    def put_workspace(payload: MemoryDocUpdate) -> dict[str, object]:
        try:
            return service.save_workspace_memory(get_root(), get_area(), payload.content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/daily")
    def post_daily(payload: DailyAppendRequest) -> dict[str, object]:
        try:
            return service.append_daily_entry(get_root(), payload.entry, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/curate")
    def post_curate() -> dict[str, object]:
        try:
            added, overview = service.curate_from_daily_logs(get_root(), get_area())
            return {"new_proposals": added, "overview": overview}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/proposals")
    def post_proposal(payload: MemoryProposalCreate) -> dict[str, object]:
        try:
            return service.create_proposal(get_root(), payload.target, payload.text, area=payload.area or get_area(), source=payload.source)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/proposals/{proposal_id}/approve")
    def approve_proposal(proposal_id: str) -> dict[str, object]:
        try:
            return service.decide_proposal(get_root(), proposal_id, approve=True, area=get_area())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/proposals/{proposal_id}/dismiss")
    def dismiss_proposal(proposal_id: str) -> dict[str, object]:
        try:
            return service.decide_proposal(get_root(), proposal_id, approve=False, area=get_area())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/config")
    def patch_config(payload: MemoryConfigPatch) -> dict[str, object]:
        try:
            return service.update_memory_config(get_root(), payload, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/heartbeat")
    def patch_heartbeat(payload: HeartbeatConfigPatch) -> dict[str, object]:
        try:
            return service.update_heartbeat_config(get_root(), payload, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/heartbeat/run")
    def post_heartbeat_run() -> dict[str, object]:
        try:
            return heartbeat.run_heartbeat(get_root(), get_area(), force=True, work_enabled=is_work_enabled(), health_enabled=health_on())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/briefings/read-all")
    def post_read_all() -> dict[str, object]:
        return heartbeat.mark_all_briefings_read(get_root(), get_area())

    @router.delete("/briefings/{briefing_id}")
    def delete_briefing(briefing_id: str) -> dict[str, object]:
        try:
            return heartbeat.dismiss_briefing(get_root(), briefing_id, get_area())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
