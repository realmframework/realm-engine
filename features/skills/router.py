"""Local-only FastAPI router for declarative SKILL.md management & progressive-disclosure dry-runs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException

from core import policy
from core.agentic_contracts import (
    SkillTestRequest,
    SkillToggleRequest,
    SkillUpsertRequest,
)
from core.pack_contracts import SkillSynthesizeRequest
from features.skills import service, synthesizer


def build_router(
    get_root: Callable[[], Path],
    get_area: Callable[[], str] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/skills", tags=["skills"], dependencies=[policy.module_access("ai_engineering", get_root)])
    resolve_area = get_area or (lambda: "knowledge_base")

    @router.get("")
    def get_skills() -> dict[str, object]:
        try:
            return service.get_skills_overview(get_root())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("")
    def upsert_skill(payload: SkillUpsertRequest) -> dict[str, object]:
        try:
            return service.save_skill(get_root(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/{slug}/toggle")
    def patch_toggle(slug: str, payload: SkillToggleRequest) -> dict[str, object]:
        try:
            return service.toggle_skill(get_root(), slug, payload.enabled)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/{slug}")
    def delete_skill(slug: str) -> dict[str, object]:
        try:
            return service.remove_skill(get_root(), slug)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/test-match")
    def post_test_match(payload: SkillTestRequest) -> dict[str, object]:
        try:
            return service.test_skill_match(get_root(), payload.query, payload.realm_class)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/sources")
    def get_sources() -> dict[str, object]:
        return {"workflows": synthesizer.list_convertible_workflows(get_root(), resolve_area())}

    @router.post("/synthesize")
    def post_synthesize(payload: SkillSynthesizeRequest) -> dict[str, object]:
        try:
            return {"draft": synthesizer.synthesize_skill_draft(get_root(), resolve_area(), payload)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
