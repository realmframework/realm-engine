"""Local-only FastAPI router for REALM v2.0 Autonomy Engine & Programming Studio."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse

from core import autonomy, policy
from core import programming_contracts as pc
from features.programming import api_lab_routes, dev_services_routes, service


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str], get_cwd: Callable[[], Path], is_local_only: Callable[[], bool] = lambda: False) -> APIRouter:
    router = APIRouter(tags=["programming", "autonomy"])
    prog_dep = [policy.module_access("programming", get_root)]
    router.include_router(api_lab_routes.build_router(is_local_only), dependencies=prog_dep)
    router.include_router(dev_services_routes.build_router(get_cwd, get_root))
    prog = APIRouter(dependencies=prog_dep)

    def _guard(fn: Callable[[], object]) -> object:
        try:
            return fn()
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/autonomy")
    def get_autonomy() -> object:
        return _guard(lambda: autonomy.get_autonomy_overview(get_root()))

    @router.post("/api/autonomy/patch")
    def post_autonomy_patch(payload: pc.AutonomyPatchRequest) -> object:
        return _guard(lambda: autonomy.apply_autonomy_patch(get_root(), scope=payload.scope, new_ceiling=payload.new_ceiling, evidence=payload.evidence, note=payload.note))

    @prog.get("/api/programming")
    def get_programming() -> object:
        return _guard(lambda: service.get_overview(get_root(), get_area(), get_cwd()))

    @prog.get("/api/programming/git")
    def get_git() -> object:
        return _guard(lambda: service.git_status(get_cwd()))

    @prog.get("/api/programming/git/diff")
    def get_git_diff(path: str = "", staged: bool = False, commit: str = "") -> object:
        return _guard(lambda: service.git_diff_view(get_cwd(), path, staged=staged, commit=commit))

    @prog.get("/api/programming/git/commit/{commit_hash}/files")
    def get_git_commit_files(commit_hash: str) -> object:
        return _guard(lambda: service.git_commit_files(get_cwd(), commit_hash))

    @prog.post("/api/programming/git/stage")
    def post_git_stage(payload: pc.GitPathRequest) -> object:
        return _guard(lambda: service.git_stage(get_cwd(), payload))

    @prog.post("/api/programming/git/unstage")
    def post_git_unstage(payload: pc.GitPathRequest) -> object:
        return _guard(lambda: service.git_unstage(get_cwd(), payload))

    @prog.post("/api/programming/git/discard")
    def post_git_discard(payload: pc.GitPathRequest) -> object:
        return _guard(lambda: service.git_discard(get_cwd(), payload))

    @prog.post("/api/programming/git/sync")
    def post_git_sync(payload: pc.GitSyncRequest) -> object:
        return _guard(lambda: service.git_sync(get_cwd(), payload, strict_local_only=is_local_only()))

    @prog.post("/api/programming/run")
    def post_run(payload: pc.RunPresetRequest) -> object:
        def _do() -> object:
            res = service.run_preset(get_root(), get_area(), get_cwd(), payload)
            return JSONResponse(status_code=202, content=res) if res.get("needs_approval") else res
        return _guard(_do)

    @prog.post("/api/programming/commit")
    def post_commit(payload: pc.GitCommitRequest) -> object:
        def _do() -> object:
            res = service.commit_changes(get_root(), get_area(), get_cwd(), payload)
            return JSONResponse(status_code=202, content=res) if res.get("needs_approval") else res
        return _guard(_do)

    @prog.post("/api/programming/decisions")
    def post_decision(payload: pc.DecisionCreateRequest) -> object:
        return _guard(lambda: service.record_decision(get_root(), get_area(), get_cwd(), payload))

    @prog.get("/api/programming/spec-handoff/{req_id}")
    def get_handoff(req_id: str) -> object:
        return _guard(lambda: service.build_spec_handoff(get_root(), get_area(), req_id))

    router.include_router(prog)
    return router
