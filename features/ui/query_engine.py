"""Compose scoped retrieval and deterministic refusal before any answer generation."""

import inspect
from collections.abc import Callable

from core.chat_prompts import build_stream_messages
from core.contracts import (
    ChatTurnRequest,
    KnowledgeChunk,
    SearchQuery,
    SearchResult,
    TutorResponse,
    WorkspaceConfig,
)
from core.conversation import DirectIntent, direct_intent
from core.scope import is_navigation, matches_scope
from core.web_search import search_web_context
from features.ui import workspace


def chat_direct_intent(payload: ChatTurnRequest) -> DirectIntent | None:
    if not payload.ask_tutor:
        return None
    return direct_intent(payload.query, payload.format_id, instructed=bool(payload.instruction_prefix.strip() or payload.use_web_search))


def direct_retrieval(payload: ChatTurnRequest, intent: DirectIntent) -> tuple[SearchQuery, list[SearchResult], dict[str, object]]:
    query = workspace.build_search_query(payload.query, None, payload.top_k, "lexical", payload.rrf_k)
    return query, [], {"label": intent.replace("_", " ").capitalize(), "intent": intent, "routed_query": payload.query, "top_k": query.top_k, "retrieval_mode": query.retrieval_mode, "rrf_k": query.rrf_k}


def direct_response(reply: str) -> TutorResponse:
    return TutorResponse(answer=reply, cited_titles=[], knowledge_gap_detected=False, recommended_topics=[])


def free_chat_retrieval(payload: ChatTurnRequest, policy: WorkspaceConfig) -> tuple[SearchQuery, list[SearchResult], dict[str, object]]:
    query = workspace.build_search_query(payload.query, None, payload.top_k, "lexical", payload.rrf_k)
    results = search_web_context(payload.query, policy) if payload.use_web_search else []
    routed: dict[str, object] = {
        "label": "Free Chat (No Vault)", "intent": "free_chat", "routed_query": payload.query,
        "top_k": payload.top_k, "retrieval_mode": "lexical", "rrf_k": payload.rrf_k,
    }
    return query, results, routed


def cited_titles(results: list[SearchResult]) -> list[str]:
    web = [r.chunk.title for r in results if (r.chunk.url or "web" in r.chunk.tags) and r.chunk.title]
    return list(dict.fromkeys([*web, *(r.chunk.title for r in results if r.chunk.title and r.chunk.title not in web)][:8]))


def retrieve(payload: ChatTurnRequest, chunks: list[KnowledgeChunk], history: list[tuple[str, str]], route: Callable[..., dict[str, object]], search: Callable[..., list[SearchResult]], embed: Callable[..., list[float]], policy: WorkspaceConfig | None = None) -> tuple[SearchQuery, list[SearchResult], dict[str, object]]:
    eco = bool(policy and policy.eco_mode)
    routed = route(payload.query, history=history[-2:] if eco else history, top_k=payload.top_k, retrieval_mode=payload.retrieval_mode, rrf_k=payload.rrf_k)
    routed_k = min(int(str(routed["top_k"])), 3) if eco else int(str(routed["top_k"]))
    if eco:
        routed = {**routed, "top_k": routed_k, "label": f"{routed['label']} · Eco"}
    query = workspace.build_search_query(str(routed["routed_query"]), payload.tag or payload.tag_filter, routed_k, str(routed["retrieval_mode"]), int(str(routed["rrf_k"])))
    query = query.model_copy(update={"doc_id": payload.doc_id, "subfolder": payload.subfolder})
    muted = {m.strip() for m in payload.muted_doc_ids if m.strip()}
    pinned = {p.strip() for p in payload.pinned_doc_ids if p.strip()}
    candidates = [
        chunk
        for chunk in chunks
        if matches_scope(chunk, query.doc_id, query.subfolder)
        and (not payload.ask_tutor or not is_navigation(chunk))
        and chunk.doc_id not in muted
    ]
    vector = embed(query.query, provider=payload.provider or "ollama", api_key=payload.api_key) if query.retrieval_mode != "lexical" and any(bool(c.embedding) for c in candidates) else None
    local_results = search(query, candidates, query_embedding=vector)
    if pinned:
        pin_existing = [r for r in local_results if r.chunk.doc_id in pinned]
        other = [r for r in local_results if r.chunk.doc_id not in pinned]
        seen = {r.chunk.id for r in local_results}
        pin_missing = [SearchResult(chunk=c, score=999.0) for c in candidates if c.doc_id in pinned and c.id not in seen]
        local_results = [*pin_existing, *pin_missing, *other][: query.top_k]
    web_results = search_web_context(query.query, policy) if (policy is not None and payload.use_web_search) else []
    stripped = [r.model_copy(update={"chunk": r.chunk.model_copy(update={"embedding": None})}) if r.chunk.embedding is not None else r for r in (*local_results, *web_results)]
    return query, stripped, routed


def answer(payload: ChatTurnRequest, results: list[SearchResult], history: list[tuple[str, str]], tutor: Callable[..., TutorResponse], policy: WorkspaceConfig, persona_instruction: str = "") -> TutorResponse | None:
    if not payload.ask_tutor:
        return None
    if not results:
        return TutorResponse(answer="No matching source passages were found in this scope. I cannot provide a grounded answer; try another question or scope.", cited_titles=[], knowledge_gap_detected=True, recommended_topics=[])
    config = workspace.build_tutor_config(payload.provider, payload.model, payload.api_key, payload.temperature)
    updates: dict[str, object] = {"daily_cloud_request_limit": policy.daily_cloud_request_limit, "daily_budget_usd_limit": policy.daily_budget_usd_limit, "response_language": policy.language}
    if policy.eco_mode:
        updates["reasoning_effort"] = "low"
        history = history[-2:]
    config = config.model_copy(update=updates)
    params = inspect.signature(tutor).parameters
    extra = {"persona_instruction": persona_instruction} if persona_instruction and ("persona_instruction" in params or any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())) else {}
    return tutor(payload.query, results, config, history=history, temperature=payload.temperature, **extra)


def browser_messages(
    agent_name: str, persona: str, fmt: str, history: list[tuple[str, str]], query: str,
    *, results: list[SearchResult] | None = None, response_language: str = "en",
    compacted_summary: str = "", attached_notes: list[dict[str, str]] | None = None,
    free_chat: bool = False, web_search_requested: bool = False,
) -> list[dict[str, str]]:
    lead = persona.strip() or f"You are {agent_name}, REALM Engine's workspace assistant."
    return build_stream_messages(
        query, results or [], history=history, response_language=response_language,
        compacted_summary=compacted_summary, attached_notes=attached_notes,
        format_instruction=fmt, free_chat=free_chat, persona_instruction=lead,
        web_search_requested=web_search_requested,
    )
