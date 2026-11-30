"""Local-only FastAPI router for SEO, AEO & GEO Studio (Bard + Hunter)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Response

from core import policy
from core import seo_contracts as sc
from features.seo import generators, service


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str], is_local_only: Callable[[], bool]) -> APIRouter:
    router = APIRouter(prefix="/api/seo", tags=["seo"], dependencies=[policy.module_access("seo_aeo_geo", get_root)])

    @router.get("")
    def get_overview() -> dict[str, object]:
        try:
            return service.get_overview(get_root(), get_area(), strict_local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/analyze")
    def post_analyze(payload: sc.SeoAnalyzeRequest) -> dict[str, object]:
        try:
            return service.run_audit(get_root(), get_area(), payload, strict_local_only=is_local_only())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/audits/{audit_id}")
    def del_audit(audit_id: str) -> dict[str, object]:
        try:
            return service.delete_audit(get_root(), get_area(), audit_id, strict_local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/schema")
    def post_schema(payload: sc.SchemaGenRequest) -> dict[str, str]:
        return generators.build_schema_jsonld(payload)

    @router.post("/briefs")
    def post_brief(payload: sc.BriefUpsertRequest) -> dict[str, object]:
        try:
            return service.upsert_brief(get_root(), get_area(), payload, strict_local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/briefs/{brief_id}/status")
    def patch_brief(brief_id: str, payload: sc.BriefStatusPatch) -> dict[str, object]:
        try:
            return service.patch_brief_status(get_root(), get_area(), brief_id, payload.status, strict_local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.delete("/briefs/{brief_id}")
    def del_brief(brief_id: str) -> dict[str, object]:
        try:
            return service.delete_brief(get_root(), get_area(), brief_id, strict_local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/briefs/{brief_id}/push-task")
    def post_push_brief(brief_id: str) -> dict[str, object]:
        try:
            return service.push_brief_to_work_board(get_root(), get_area(), brief_id, strict_local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/profile")
    def put_profile(payload: sc.SiteProfileUpdateRequest) -> dict[str, object]:
        try:
            return service.update_site_profile(get_root(), get_area(), payload, strict_local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/robots-snippet")
    def get_robots(allow_search: bool = True, allow_training: bool = False) -> dict[str, str]:
        return {"robots_snippet": generators.build_robots_ai_snippet(allow_search=allow_search, allow_training=allow_training)}

    @router.get("/llms.txt")
    def get_llms_txt() -> Response:
        st = service.load_state(get_root(), get_area() or "knowledge_base")
        txt = generators.build_llms_txt(st.site_profile, st.briefs)
        return Response(content=txt, media_type="text/plain; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="llms.txt"'})

    @router.get("/report.md")
    def get_report_md() -> Response:
        area = get_area() or "knowledge_base"
        st = service.load_state(get_root(), area)
        return Response(content=generators.build_audit_markdown(st, area), media_type="text/markdown; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="seo-aeo-geo-report.md"'})

    return router
