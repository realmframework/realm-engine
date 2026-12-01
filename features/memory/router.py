"""Local-only FastAPI router for Living Memory (USER.md / MEMORY.md), Curation & Heartbeat."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from core import agent_personas, audit_log, person_card
from core.memory_contracts import (
    DailyAppendRequest,
    HeartbeatConfigPatch,
    MemoryConfigPatch,
    MemoryDocUpdate,
    MemoryProposalCreate,
)
from core.person_contracts import PersonCardState, PersonCardUpdate
from features.memory import heartbeat, service


def build_router(
    get_root: Callable[[], Path],
    get_area: Callable[[], str],
    is_work_enabled: Callable[[], bool],
    is_health_enabled: Callable[[], bool] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/memory", tags=["memory"])
    health_on = is_health_enabled or (lambda: False)
    @router.get("")
    def get_overview(request: Request) -> dict[str, object]:
        try:
            if request.scope.get("realm_companion_request"):
                return service.get_companion_briefings(get_root())
            return service.get_memory_overview(get_root(), get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/user")
    def put_user(payload: MemoryDocUpdate) -> dict[str, object]:
        try:
            return service.save_user_memory(get_root(), payload.content, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.put("/workspace")
    def put_workspace(payload: MemoryDocUpdate) -> dict[str, object]:
        try:
            return service.save_workspace_memory(get_root(), get_area(), payload.content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/daily")
    def post_daily(payload: DailyAppendRequest) -> dict[str, object]:
        try:
            return service.append_daily_entry(get_root(), payload.entry, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/curate")
    def post_curate() -> dict[str, object]:
        try:
            added, overview = service.curate_from_daily_logs(get_root(), get_area())
            return {"new_proposals": added, "overview": overview}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/proposals")
    def post_proposal(payload: MemoryProposalCreate) -> dict[str, object]:
        try:
            return service.create_proposal(get_root(), payload.target, payload.text, area=payload.area or get_area(), source=payload.source)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/proposals/{proposal_id}/approve")
    def approve_proposal(proposal_id: str) -> dict[str, object]:
        try:
            return service.decide_proposal(get_root(), proposal_id, approve=True, area=get_area())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/proposals/{proposal_id}/dismiss")
    def dismiss_proposal(proposal_id: str) -> dict[str, object]:
        try:
            return service.decide_proposal(get_root(), proposal_id, approve=False, area=get_area())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/config")
    def patch_config(payload: MemoryConfigPatch) -> dict[str, object]:
        try:
            return service.update_memory_config(get_root(), payload, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/heartbeat")
    def patch_heartbeat(payload: HeartbeatConfigPatch) -> dict[str, object]:
        try:
            return service.update_heartbeat_config(get_root(), payload, get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/heartbeat/run")
    def post_heartbeat_run() -> dict[str, object]:
        try:
            return heartbeat.run_heartbeat(get_root(), get_area(), force=True, work_enabled=is_work_enabled(), health_enabled=health_on())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/briefings/read-all")
    def post_read_all() -> dict[str, object]:
        return heartbeat.mark_all_briefings_read(get_root(), get_area())

    @router.delete("/briefings/{briefing_id}")
    def delete_briefing(briefing_id: str) -> dict[str, object]:
        try:
            return heartbeat.dismiss_briefing(get_root(), briefing_id, get_area())
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.get("/person-card")
    def get_person_card() -> dict[str, object]:
        root = get_root()
        card = person_card.load_person_card(root)
        return {"card": card.model_dump(), "agent_visibility": person_card.agent_visibility_map(card, agent_personas.list_agents(root))}

    @router.put("/person-card")
    def put_person_card(payload: PersonCardUpdate) -> dict[str, object]:
        root = get_root()
        try:
            saved = person_card.save_person_card(root, PersonCardState(**payload.model_dump()))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        audit_log.record_audit_event(root, "person_card_update", area=get_area(), detail=f"facets={len(saved.facets)}")
        return {"card": saved.model_dump(), "agent_visibility": person_card.agent_visibility_map(saved, agent_personas.list_agents(root))}

    @router.get("/person-card/preview")
    def preview_person_card(agent_id: str = "saga", local: bool = True) -> dict[str, object]:
        root = get_root()
        ag = agent_personas.get_agent(root, agent_id)
        card = person_card.load_person_card(root)
        vis, withheld = person_card.resolve_visible_facets(card, agent_id=ag.id, realm_class=ag.realm_class, is_local_model=local)
        prompt = person_card.build_person_card_prompt_block(root, agent_id=ag.id, realm_class=ag.realm_class, is_local_model=local)
        return {"agent_id": ag.id, "agent_name": ag.name, "realm_class": ag.realm_class, "is_local_model": local, "visible": [f.title for f in vis], "withheld": [f.title for f in withheld], "prompt_preview": prompt}

    return router
