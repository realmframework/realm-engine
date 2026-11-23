"""Local-only FastAPI router for Built-In Browser & Web Pilot (Hunter + Isolated CDP)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from core import browser_contracts as bc
from features.browser_pilot import service


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str], is_local_only: Callable[[], bool]) -> APIRouter:
    router = APIRouter(prefix="/api/browser", tags=["browser"])

    @router.get("")
    def get_overview() -> dict[str, object]:
        try:
            return service.get_overview(get_root(), get_area(), strict_local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/navigate")
    def post_navigate(payload: bc.BrowserNavigateRequest) -> dict[str, object]:
        try:
            return service.navigate(get_root(), get_area(), payload.url, strict_local_only=is_local_only())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/interact")
    def post_interact(payload: bc.BrowserInteractRequest) -> object:
        try:
            res = service.interact(get_root(), get_area(), payload, strict_local_only=is_local_only())
            if res.get("needs_approval"):
                return JSONResponse(status_code=202, content=res)
            return res
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/nav/{action}")
    def post_nav(action: bc.BrowserNavAction) -> dict[str, object]:
        try:
            return service.nav_step(get_root(), get_area(), action, strict_local_only=is_local_only())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/close")
    def post_close() -> dict[str, object]:
        service.close_session()
        return service.get_overview(get_root(), get_area(), strict_local_only=is_local_only())

    @router.get("/dom")
    def get_dom() -> dict[str, str]:
        try:
            return service.extract_rendered_dom()
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/clip")
    def post_clip(payload: bc.BrowserClipRequest) -> dict[str, object]:
        try:
            return service.clip_current_page(get_root(), get_area(), payload.filename)
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/bookmarks")
    def post_bookmark(payload: bc.BookmarkCreateRequest) -> dict[str, object]:
        try:
            return service.add_bookmark(get_root(), get_area(), payload, strict_local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/bookmarks/{bm_id}")
    def del_bookmark(bm_id: str) -> dict[str, object]:
        try:
            return service.delete_bookmark(get_root(), get_area(), bm_id, strict_local_only=is_local_only())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    return router
