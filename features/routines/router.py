"""Local-only FastAPI router for Calendar Scheduled Agent Routines."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse

from core import policy
from core.ai_stream import StreamMessagesFn
from core.contracts import WorkspaceConfig
from core.json_store import require_area_header, store_lock, utc_now
from core.routine_contracts import (
    RoutineCreateBody,
    RoutinePatchBody,
    RoutineRunBody,
    RoutinesState,
)
from features.routines import service, store


def _payload(root: Path, state: RoutinesState, area: str, extra: dict[str, object] | None = None) -> dict[str, object]:
    return {
        "routines": [store.serialize_routine(r) for r in state.routines],
        "runs": [r.model_dump() for r in state.runs],
        "templates": [store.serialize_routine(t) for t in store.starter_templates(utc_now())],
        "area": area,
        "policy_disabled": bool(policy.load_admin_policy(root).disable_scheduled_routines),
        **(extra or {}),
    }


def build_router(
    get_config: Callable[[], WorkspaceConfig],
    stream_messages: StreamMessagesFn,
    get_root: Callable[[], Path],
    search_provider: Callable[[WorkspaceConfig], Callable[[str], str]] | None = None,
    save_note_provider: Callable[[WorkspaceConfig], Callable[[str, str], str]] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/routines", tags=["routines"])

    def _ctx(request: Request | None = None) -> tuple[WorkspaceConfig, Path, Path]:
        cfg, root = get_config(), get_root()
        if request is not None:
            require_area_header(request, cfg)
        if not cfg.knowledge_dir:
            raise HTTPException(status_code=400, detail="Select or create a workspace before managing routines.")
        return cfg, root, store.routines_path(cfg.knowledge_dir, root)

    @router.get("")
    def api_list_routines() -> dict[str, object]:
        cfg, root = get_config(), get_root()
        if not cfg.knowledge_dir:
            return _payload(root, RoutinesState(), "")
        path = store.routines_path(cfg.knowledge_dir, root)
        with store_lock(path):
            return _payload(root, store.load_routines(path), cfg.knowledge_dir)

    @router.post("")
    def api_create_routine(request: Request, body: RoutineCreateBody) -> dict[str, object]:
        cfg, root, path = _ctx(request)
        if policy.load_admin_policy(root).disable_scheduled_routines:
            raise HTTPException(status_code=403, detail="Scheduled routines are disabled by organization policy.")
        with store_lock(path):
            try:
                nxt, item = store.add_routine(store.load_routines(path), body)
                saved = store.save_routines(nxt, path)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            return _payload(root, saved, cfg.knowledge_dir, {"item": store.serialize_routine(item)})

    @router.patch("/{routine_id}")
    def api_patch_routine(request: Request, routine_id: str, body: RoutinePatchBody) -> dict[str, object]:
        cfg, root, path = _ctx(request)
        with store_lock(path):
            try:
                nxt, item = store.update_routine(store.load_routines(path), routine_id, body.model_dump(exclude_unset=True))
                if item is None:
                    raise HTTPException(status_code=404, detail="Routine not found")
                saved = store.save_routines(nxt, path)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            return _payload(root, saved, cfg.knowledge_dir, {"item": store.serialize_routine(item)})

    @router.delete("/{routine_id}")
    def api_delete_routine(request: Request, routine_id: str) -> dict[str, object]:
        cfg, root, path = _ctx(request)
        with store_lock(path):
            nxt, ok = store.delete_routine(store.load_routines(path), routine_id)
            if not ok:
                raise HTTPException(status_code=404, detail="Routine not found")
            return _payload(root, store.save_routines(nxt, path), cfg.knowledge_dir, {"ok": True})

    @router.post("/from-template/{template_id}")
    def api_install_template(request: Request, template_id: str) -> dict[str, object]:
        cfg, root, path = _ctx(request)
        if policy.load_admin_policy(root).disable_scheduled_routines:
            raise HTTPException(status_code=403, detail="Scheduled routines are disabled by organization policy.")
        with store_lock(path):
            try:
                nxt, item = store.install_template(store.load_routines(path), template_id)
                if item is None:
                    raise HTTPException(status_code=404, detail="Template not found")
                saved = store.save_routines(nxt, path)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            return _payload(root, saved, cfg.knowledge_dir, {"item": store.serialize_routine(item)})

    @router.post("/{routine_id}/plan")
    def api_plan_routine(request: Request, routine_id: str) -> dict[str, object]:
        cfg, root, path = _ctx(request)
        with store_lock(path):
            item = next((r for r in store.load_routines(path).routines if r.id == routine_id), None)
        if item is None:
            raise HTTPException(status_code=404, detail="Routine not found")
        return {"plan": service.build_routine_plan(root, cfg, item).model_dump()}

    @router.post("/{routine_id}/run")
    async def api_run_routine(request: Request, routine_id: str, body: RoutineRunBody) -> JSONResponse:
        cfg, root, path = _ctx(request)
        with store_lock(path):
            item = next((r for r in store.load_routines(path).routines if r.id == routine_id), None)
        if item is None:
            raise HTTPException(status_code=404, detail="Routine not found")
        s_fn = search_provider(cfg) if search_provider else None
        n_fn = save_note_provider(cfg) if save_note_provider else None
        try:
            res = await service.run_routine(root, cfg.knowledge_dir, cfg, item, stream_messages=stream_messages, search_fn=s_fn, save_note_fn=n_fn, approved=body.approved, trigger_source=body.trigger_source)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        with store_lock(path):
            overview = _payload(root, store.load_routines(path), cfg.knowledge_dir)
        return JSONResponse(status_code=202 if res.get("needs_approval") else 200, content={**res, **overview})

    return router
