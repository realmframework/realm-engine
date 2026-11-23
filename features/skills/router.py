"""Local-only FastAPI router for declarative SKILL.md management & progressive-disclosure dry-runs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException

from core.agentic_contracts import (
    SkillTestRequest,
    SkillToggleRequest,
    SkillUpsertRequest,
)
from features.skills import service


def build_router(get_root: Callable[[], Path]) -> APIRouter:
    router = APIRouter(prefix="/api/skills", tags=["skills"])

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

    return router
