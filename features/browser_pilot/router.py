"""Local-only FastAPI router for Built-In Browser, live CDP SSE screencast & Web Pilot."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse

from core import ai_stream, native_browser
from core import browser_contracts as bc
from core.contracts import WorkspaceConfig
from features.browser_pilot import bridge, pilot, service, stream, vault_routes

build_agent_bridge = bridge.build_agent_bridge


def build_router(
    get_root: Callable[[], Path],
    get_area: Callable[[], str],
    is_local_only: Callable[[], bool],
    get_config: Callable[[], WorkspaceConfig] | None = None,
    stream_messages: ai_stream.StreamMessagesFn | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/browser", tags=["browser"])
    router.include_router(vault_routes.build_router())

    @router.get("")
    def get_overview() -> dict[str, object]:
        try:
            return service.get_overview(get_root(), get_area(), strict_local_only=is_local_only())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/stream")
    async def stream_viewport(request: Request) -> StreamingResponse:
        if is_local_only():
            raise HTTPException(status_code=403, detail="Built-In Browser is blocked while Local-Only Lock is ON.")
        return StreamingResponse(stream.sse_screencast(request), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @router.post("/navigate")
    def post_navigate(payload: bc.BrowserNavigateRequest) -> dict[str, object]:
        try:
            return service.navigate(get_root(), get_area(), payload.url, strict_local_only=is_local_only(), viewport_w=payload.viewport_w, viewport_h=payload.viewport_h, dpr=payload.dpr, color_scheme=payload.color_scheme, allow_loopback=payload.allow_loopback)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/resize")
    def post_resize(payload: bc.BrowserResizeRequest) -> dict[str, object]:
        try:
            return service.resize(get_root(), get_area(), payload, strict_local_only=is_local_only())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/native-bounds")
    def post_native_bounds(payload: bc.BrowserNativeBoundsRequest) -> dict[str, bool]:
        ok = native_browser.set_bounds(payload.visible, payload.x, payload.y, payload.width, payload.height, payload.color_scheme)
        return {"native": ok}

    @router.post("/interact")
    def post_interact(payload: bc.BrowserInteractRequest) -> object:
        try:
            res = service.interact(get_root(), get_area(), payload, strict_local_only=is_local_only())
            return JSONResponse(status_code=202, content=res) if res.get("needs_approval") else res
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

    @router.post("/tabs")
    def post_create_tab(payload: bc.BrowserTabCreateRequest | None = None) -> dict[str, object]:
        try:
            req = payload or bc.BrowserTabCreateRequest()
            return service.create_tab(get_root(), get_area(), req, strict_local_only=is_local_only())
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/tabs/{tab_id}/activate")
    def post_activate_tab(tab_id: str) -> dict[str, object]:
        return service.activate_tab(get_root(), get_area(), tab_id, strict_local_only=is_local_only())

    @router.delete("/tabs/{tab_id}")
    def delete_tab(tab_id: str) -> dict[str, object]:
        return service.close_tab(get_root(), get_area(), tab_id, strict_local_only=is_local_only())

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

    @router.post("/pilot/plan")
    def post_pilot_plan(payload: bc.BrowserPilotStepRequest) -> dict[str, object]:
        return {"plan": pilot.build_pilot_plan(payload.goal, payload.start_url, payload.agent_id, get_root())}

    @router.post("/pilot/step")
    async def post_pilot_step(payload: bc.BrowserPilotStepRequest) -> object:
        cfg = get_config() if get_config is not None else WorkspaceConfig(knowledge_dir=get_area(), strict_local_only=is_local_only())
        try:
            res = await pilot.execute_pilot_step(get_root(), get_area(), cfg, payload, stream_messages=stream_messages, strict_local_only=is_local_only())
            return JSONResponse(status_code=202, content=res) if res.get("needs_approval") else res
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
