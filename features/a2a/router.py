"""Local-only FastAPI router for A2A Agent Cards (/.well-known/agent.json) & Party Delegation."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from core.agentic_contracts import A2ADelegateRequest, A2ARulePatch
from features.a2a import service


def build_router(
    get_root: Callable[[], Path],
    get_area: Callable[[], str],
    get_active_agent: Callable[[], str],
    run_llm: service.RunHandoffLlmFn | None = None,
) -> APIRouter:
    router = APIRouter(tags=["a2a"])

    @router.get("/.well-known/agent.json")
    def get_well_known(request: Request) -> dict[str, object]:
        try:
            return service.build_well_known_card(get_root(), get_active_agent(), str(request.base_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/a2a")
    def get_overview(request: Request) -> dict[str, object]:
        try:
            return service.get_a2a_overview(get_root(), get_active_agent(), str(request.base_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/api/a2a/cards")
    def get_cards(request: Request) -> dict[str, object]:
        try:
            cards = service.build_agent_cards(get_root(), str(request.base_url))
            return {"cards": [c.model_dump() for c in cards]}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/api/a2a/rules")
    def patch_rule(payload: A2ARulePatch, request: Request) -> dict[str, object]:
        try:
            return service.set_delegation_rule(
                get_root(), payload.from_agent, payload.to_agent, payload.allowed,
                active_agent_id=get_active_agent(), base_url=str(request.base_url),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/api/a2a/delegate")
    def post_delegate(payload: A2ADelegateRequest, request: Request) -> dict[str, object]:
        try:
            return service.delegate_task(
                get_root(), payload.from_agent, payload.to_agent, payload.task,
                area=get_area(), mode=payload.mode,
                active_agent_id=get_active_agent(), base_url=str(request.base_url),
                run_llm=run_llm,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
