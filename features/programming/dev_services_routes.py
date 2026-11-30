"""Local-only FastAPI sub-router for 1-click Dev Services (Docker Compose, npm, custom stacks)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from core import autonomy_rules, policy
from core.dev_services_contracts import DevServiceActionRequest, DevServiceCreateRequest
from core.runtime import data_root
from features.programming import dev_services_runner as runner
from features.programming import dev_services_store as store


def build_router(get_cwd: Callable[[], Path], get_root: Callable[[], Path] | None = None) -> APIRouter:
    root_fn = get_root or data_root
    router = APIRouter(prefix="/api/programming/services", tags=["dev-services"], dependencies=[policy.module_access("programming", root_fn)])

    def _guard(fn: Callable[[], object]) -> object:
        try:
            return fn()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _gate_exec(payload: DevServiceActionRequest) -> JSONResponse | None:
        gate = autonomy_rules.check_action_gate(root_fn(), "tier_3", approved=payload.approved)
        if gate.get("needs_approval"):
            return JSONResponse(status_code=202, content={"needs_approval": True, "gate": gate, "service_id": payload.service_id})
        return None

    @router.get("")
    def get_services() -> object:
        return _guard(lambda: runner.list_services_overview(get_cwd()))

    @router.post("/start")
    def post_start(payload: DevServiceActionRequest) -> object:
        if paused := _gate_exec(payload):
            return paused
        return _guard(lambda: {"run": runner.start_service(get_cwd(), payload), "overview": runner.list_services_overview(get_cwd())})

    @router.post("/stop")
    def post_stop(payload: DevServiceActionRequest) -> object:
        return _guard(lambda: {"run": runner.stop_service(get_cwd(), payload), "overview": runner.list_services_overview(get_cwd())})

    @router.post("/restart")
    def post_restart(payload: DevServiceActionRequest) -> object:
        if paused := _gate_exec(payload):
            return paused
        return _guard(lambda: {"run": runner.restart_service(get_cwd(), payload), "overview": runner.list_services_overview(get_cwd())})

    @router.post("/stop-all")
    def post_stop_all() -> object:
        return _guard(lambda: {"stopped": runner.stop_all_services(get_cwd()), "overview": runner.list_services_overview(get_cwd())})

    @router.get("/{service_id}/logs")
    def get_service_logs(service_id: str) -> object:
        return _guard(lambda: runner.get_logs(get_cwd(), service_id))

    @router.post("/custom")
    def post_custom(payload: DevServiceCreateRequest) -> object:
        return _guard(lambda: {"custom": [c.model_dump() for c in store.save_custom_service(get_cwd(), payload)], "overview": runner.list_services_overview(get_cwd())})

    @router.delete("/custom/{service_id}")
    def del_custom(service_id: str) -> object:
        return _guard(lambda: {"custom": [c.model_dump() for c in store.delete_custom_service(get_cwd(), service_id)], "overview": runner.list_services_overview(get_cwd())})

    return router
