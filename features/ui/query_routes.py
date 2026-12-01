"""Area and conversation-scope admission before retrieval, embeddings and tutoring."""

from collections.abc import Callable

from fastapi import APIRouter, Header, HTTPException, Request

from core import browser_tools, cancellation, context_meter, contracts, model_routing
from core.agent_personas import active_persona_prompt, get_agent
from core.ai_stream import is_local_model_call
from core.conversation import direct_reply
from core.output_formats import build_format_instruction, resolve_chat_answer_format
from features.ui import chat_store, query_engine, selection, stream_routes, workspace
from features.ui.areas import area_identity
from features.ui.privacy import require_local


def build_router(
    config: Callable[[], contracts.WorkspaceConfig],
    index: Callable[[], list[contracts.KnowledgeChunk]],
    route: Callable[..., dict[str, object]],
    search: Callable[..., list[contracts.SearchResult]],
    embed: Callable[..., list[float]],
    tutor: Callable[..., contracts.TutorResponse],
    stream_tutor: stream_routes.StreamTutorFn | None = None,
    call_tools: browser_tools.CallToolsFn | None = None,
    browser_bridge: browser_tools.BrowserBridge | None = None,
) -> APIRouter:
    router = APIRouter()
    if stream_tutor is not None:
        router.include_router(stream_routes.build_router(config, index, route, search, embed, stream_tutor, call_tools=call_tools, browser_bridge=browser_bridge))

    @router.post("/api/requests/{request_id}/cancel")
    def cancel_active_request(request_id: str) -> dict[str, bool]:
        return {"cancelled": cancellation.cancel_request(request_id)}

    @router.get("/api/search")
    def search_api(request: Request, q: str = "", tag: str | None = None, ask_tutor: bool = False, use_web_search: bool = False, provider: str | None = None, model: str | None = None, top_k: int = 5, retrieval_mode: str = "hybrid", rrf_k: int = 60, temperature: float = 0.2, subfolder: str | None = None, doc_id: str | None = None, x_api_key: str | None = Header(default=None, alias="x-api-key"), x_request_id: str | None = Header(default=None, alias="x-request-id")) -> dict[str, object]:
        if request.scope.get("realm_companion_request"):
            if ask_tutor or use_web_search:
                raise HTTPException(status_code=403, detail="Companion offers local search only.")
            provider, model, retrieval_mode, x_api_key = None, None, "lexical", None
        token = cancellation.begin_request(x_request_id)
        try:
            with workspace.STATE_LOCK:
                active = config()
                workspace.require_area(request, active)
                require_local(active, provider, model)
                chunks = list(index())
            bounded = workspace.build_search_query(q, tag, top_k, retrieval_mode, rrf_k)
            payload = contracts.ChatTurnRequest(query=q, tag=tag, ask_tutor=ask_tutor, use_web_search=use_web_search, provider=provider, model=model, api_key=x_api_key, top_k=bounded.top_k, retrieval_mode=bounded.retrieval_mode, rrf_k=bounded.rrf_k, temperature=max(0.0, min(1.0, temperature)), subfolder=subfolder, doc_id=doc_id)
            query, results, routed = query_engine.retrieve(payload, chunks, [], route, search, embed, active)
            cancellation.check_cancelled()
            response = query_engine.answer(payload, results, [], tutor, active)
            cancellation.check_cancelled()
            return {"area": active.knowledge_dir, "active_dirs": active.active_dirs, "doc_id": doc_id, "subfolder": subfolder, "is_knowledge_gap": bool(q.strip() and not results), "results": [r.model_dump() for r in results], "tutor": response.model_dump() if response else None, "rag_config": {"retrieval_mode": query.retrieval_mode, "top_k": query.top_k, "rrf_k": query.rrf_k, "temperature": payload.temperature, "router_label": routed["label"], "intent": routed["intent"]}}
        except InterruptedError as exc:
            raise HTTPException(status_code=499, detail=str(exc)) from exc
        finally:
            cancellation.end_request(x_request_id, token)

    @router.post("/api/chats/{chat_id}/turn")
    def append(chat_id: str, payload: contracts.ChatTurnRequest, request: Request, x_api_key: str | None = Header(default=None, alias="x-api-key"), x_request_id: str | None = Header(default=None, alias="x-request-id")) -> dict[str, object]:
        token = cancellation.begin_request(x_request_id)
        try:
            with workspace.STATE_LOCK:
                active = config()
                workspace.require_area(request, active)
                require_local(active, payload.provider, payload.model)
                if not active.active_dirs:
                    raise HTTPException(status_code=400, detail="Create or link a workspace first, or use Free Chat.")
                intent = query_engine.chat_direct_intent(payload)
                area, chunks = active.knowledge_dir, ([] if intent else list(index()))
                path = chat_store.area_chat_path(area)
                identities = {name: area_identity(name, workspace.REPO_ROOT) for name in active.active_dirs}
                existing = chat_store.get_chat_session(chat_id, path)
                if existing and not selection.chat_matches(existing, active):
                    raise HTTPException(status_code=404, detail="Chat does not belong to this area")
                if existing:
                    if {"subfolder", "doc_id"}.intersection(payload.model_fields_set) and (payload.subfolder, payload.doc_id) != (existing.subfolder, existing.doc_id):
                        raise HTTPException(status_code=409, detail="Conversation scope is locked. Start a new chat to change it.")
                    payload = payload.model_copy(update={"subfolder": existing.subfolder, "doc_id": existing.doc_id})
                payload = payload.model_copy(update={"api_key": x_api_key or payload.api_key})
                base_ag = get_agent(workspace.REPO_ROOT, payload.agent_id or active.active_agent, saga_name_override=active.agent_name)
                eff_prov, eff_model, eff_key, is_pinned, model_notice = model_routing.resolve_agent_model(base_ag, active, payload.provider, payload.model, payload.api_key)
                require_local(active, eff_prov, eff_model)
                agent, persona_instr = (base_ag, "") if intent else active_persona_prompt(workspace.REPO_ROOT, base_ag.id, active.agent_name, area=area, query=payload.query, is_local_model=is_local_model_call(active, eff_prov, eff_model))
            _, full_history, _ = context_meter.active_history_for_session(existing)
            history = full_history[-2:]
            query, results, routed = query_engine.direct_retrieval(payload, intent) if intent else query_engine.retrieve(payload, chunks, history, route, search, embed, active)
            cancellation.check_cancelled()
            if payload.ask_tutor and not intent:
                model_routing.maybe_unload_previous_ollama(eff_prov, eff_model or "")
            tutor_q = f"{payload.instruction_prefix.strip()}\n\n{payload.query}" if payload.instruction_prefix.strip() else payload.query
            tutor_payload = payload.model_copy(update={"query": tutor_q, "provider": eff_prov, "model": eff_model or None, "api_key": eff_key})
            fmt = None if intent else resolve_chat_answer_format(workspace.REPO_ROOT, payload.format_id, agent.default_format, active.default_answer_format, payload.query)
            instructions = "\n\n".join(part for part in (persona_instr, build_format_instruction(fmt) if fmt else "") if part)
            response = query_engine.direct_response(direct_reply(intent, active, agent.name, agent.role, eff_prov, eff_model)) if intent else query_engine.answer(tutor_payload, results, history, tutor, active, persona_instruction=instructions)
            cancellation.check_cancelled()
            telemetry: dict[str, object] = {"mode": intent} if intent else {"provider": eff_prov, "model": eff_model, "pinned_agent_model": is_pinned, **({"notice": model_notice} if model_notice else {})}
            turn = contracts.ChatTurn(query=payload.query, tag=payload.tag, ask_tutor=payload.ask_tutor, tutor=response, results=results, created_at=chat_store.utc_now_iso(), top_k=query.top_k, retrieval_mode=query.retrieval_mode, rrf_k=query.rrf_k, temperature=payload.temperature, subfolder=payload.subfolder, doc_id=payload.doc_id, telemetry=telemetry, format_name=fmt.name if fmt else "", agent_id=agent.id, agent_name=agent.name)
            with workspace.STATE_LOCK:
                cancellation.check_cancelled()
                if not selection.identities_unchanged(workspace.REPO_ROOT, identities):
                    raise HTTPException(status_code=409, detail="Knowledge area was deleted while the answer was being prepared")
                latest = chat_store.get_chat_session(chat_id, path)
                if existing is not None and latest is None:
                    raise HTTPException(status_code=409, detail="Chat session was deleted or moved while the answer was being prepared")
                if latest and (not selection.chat_matches(latest, active) or (latest.subfolder, latest.doc_id) != (payload.subfolder, payload.doc_id)):
                    raise HTTPException(status_code=409, detail="Conversation scope changed during this request. Start a new chat.")
                return {**chat_store.append_chat_turn(chat_id, turn, path, area, active.active_dirs).model_dump(), "router_decision": routed}
        except InterruptedError as exc:
            raise HTTPException(status_code=499, detail=str(exc)) from exc
        finally:
            cancellation.end_request(x_request_id, token)

    return router
