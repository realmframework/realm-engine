"""Local-only FastAPI router for Requirements Engineering Studio (Mage + Hunter)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response

from core import policy
from core import req_contracts as rc
from features.requirements import exporters, linter, service


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str]) -> APIRouter:
    router = APIRouter(prefix="/api/requirements", tags=["requirements"], dependencies=[policy.module_access("requirements_eng", get_root)])

    @router.get("")
    def get_overview() -> dict[str, object]:
        try:
            return service.get_overview(get_root(), get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/items")
    def post_item(payload: rc.RequirementUpsertRequest) -> dict[str, object]:
        try:
            return service.upsert_requirement(get_root(), get_area(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/items/{req_id}/status")
    def patch_status(req_id: str, payload: rc.RequirementStatusPatch) -> dict[str, object]:
        try:
            return service.patch_status(get_root(), get_area(), req_id, payload.status)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.delete("/items/{req_id}")
    def del_item(req_id: str) -> dict[str, object]:
        try:
            return service.delete_requirement(get_root(), get_area(), req_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/items/{req_id}/push-task")
    def post_push_task(req_id: str) -> dict[str, object]:
        try:
            return service.push_to_work_board(get_root(), get_area(), req_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/vision")
    def put_vision(payload: rc.VisionUpdateRequest) -> dict[str, object]:
        try:
            return service.update_vision(get_root(), get_area(), payload.project_vision)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/baselines")
    def post_baseline(payload: rc.BaselineCreateRequest) -> dict[str, object]:
        try:
            return service.create_baseline(get_root(), get_area(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/baselines/{baseline_id}")
    def del_baseline(baseline_id: str) -> dict[str, object]:
        try:
            return service.delete_baseline(get_root(), get_area(), baseline_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/srs.md")
    def get_srs_md() -> Response:
        area = get_area() or "knowledge_base"
        st = service.load_state(get_root(), area)
        md = exporters.build_srs_markdown(st, area, linter.lint_catalog(st))
        return Response(content=md, media_type="text/markdown; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="requirements-srs.md"'})

    @router.get("/acceptance.feature")
    def get_feature() -> Response:
        area = get_area() or "knowledge_base"
        st = service.load_state(get_root(), area)
        return Response(content=exporters.build_gherkin_feature(st, area), media_type="text/plain; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="acceptance.feature"'})

    @router.get("/traceability.csv")
    def get_trace_csv() -> Response:
        area = get_area() or "knowledge_base"
        st = service.load_state(get_root(), area)
        csv_txt = exporters.build_traceability_csv(st, linter.lint_catalog(st))
        return Response(content=csv_txt, media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="traceability-matrix.csv"'})

    return router
