"""Stateless, read-only public API routes for websites (REALM_MODE=public)."""

from collections.abc import Callable
from threading import BoundedSemaphore
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from core import contracts
from core.scope import is_navigation, matches_scope
from features.ui import public_admission, public_prompt, public_proxy
from features.ui.graph_data import area_graph
from features.ui.public_catalog import build_public_catalog
from features.ui.public_rate_limit import QuotaChecker, hash_client_ip

_is_trusted_proxy_peer = public_proxy.is_trusted_proxy_peer
_client_ip = public_proxy.client_ip


def safe_public_url(raw: str) -> str:
    """Allow only http(s) or safe root-relative URLs on public API responses."""
    cleaned = raw.strip()
    if not cleaned or any(ord(c) < 32 for c in cleaned):
        return ""
    if cleaned.startswith("/") and not cleaned.startswith("//"):
        return cleaned
    parsed = urlparse(cleaned)
    return cleaned if parsed.scheme in {"http", "https"} and parsed.netloc else ""


def _filter_area_chunks(chunks: list[contracts.KnowledgeChunk], area: str | None, selected: list[str] | None = None) -> list[contracts.KnowledgeChunk]:
    allowed = {item.strip() for item in (selected or []) if item.strip()}
    if area and area.strip():
        allowed.add(area.strip())
    return [c for c in chunks if c.area in allowed] if allowed else chunks


def _serialize_results(results: list[contracts.SearchResult]) -> list[dict[str, object]]:
    return [{"score": round(r.score, 4), "url": safe_public_url(r.chunk.url), "chunk": r.chunk.model_dump(exclude={"embedding", "file_path"})} for r in results]


def _citation_links(cited_titles: list[str], results: list[contracts.SearchResult]) -> list[dict[str, str]]:
    by_title, links, seen = {r.chunk.title: r.chunk for r in results}, [], set()
    for title in cited_titles:
        if title in seen:
            continue
        seen.add(title)
        chunk = by_title.get(title) or next((r.chunk for r in results if r.chunk.title.startswith(title) or title in r.chunk.title), None)
        links.append({"title": title, "url": safe_public_url(chunk.url) if chunk else "", "area": chunk.area if chunk else "", "doc_id": chunk.doc_id if chunk else ""})
    return links


def build_router(
    published_areas: list[contracts.KnowledgeArea], chunks: list[contracts.KnowledgeChunk], settings: dict[str, object],
    route_intent: Callable[..., dict[str, object]], search_fn: Callable[..., list[contracts.SearchResult]],
    embed_fn: Callable[..., list[float]], tutor_fn: Callable[..., contracts.TutorResponse],
    estimate_fn: Callable[..., tuple[int, float]], quota_check: QuotaChecker,
) -> APIRouter:
    router, url_template = APIRouter(prefix="/api/public", tags=["public"]), str(settings.get("url_template", ""))
    trust_proxy, trusted_hops = bool(settings.get("trust_proxy", False)), max(1, int(str(settings.get("trusted_hops", 1))))
    trusted_nets = public_proxy.parse_trusted_proxies(settings.get("trusted_proxies"))
    embed_provider = str(settings.get("embed_provider", ""))

    search_slots, ai_slots, admit_work = BoundedSemaphore(4), BoundedSemaphore(4), public_admission.make_work_limiter()

    def admit(request: Request) -> None:
        visitor = public_proxy.client_ip(request, trust_proxy, trusted_hops, trusted_nets)
        if not admit_work(hash_client_ip(visitor)):
            raise HTTPException(status_code=429, detail="Public request limit reached. Try again shortly.", headers={"Retry-After": "1"})

    max_passage_bytes = max((public_prompt.evidence_bytes([public_prompt.scoped_evidence(c)]) for c in chunks), default=0)

    def run_search(query: contracts.SearchQuery, scoped: list[contracts.KnowledgeChunk], request: Request, *, reserved: bool | None = None) -> list[contracts.SearchResult]:
        if not search_slots.acquire(blocking=False):
            raise HTTPException(status_code=429, detail="Public search is busy. Try again shortly.")
        try:
            vector = None
            if embed_provider and query.query.strip() and any(c.embedding for c in scoped):
                visitor = public_proxy.client_ip(request, trust_proxy, trusted_hops, trusted_nets)
                cost = 0.0 if embed_provider == "ollama" else estimate_fn(query.query, provider=embed_provider, output_tokens=0)[1]
                admitted = reserved if reserved is not None else quota_check(visitor, cost) is None
                if admitted:
                    vector = embed_fn(query.query, provider=embed_provider)
            return search_fn(query, scoped, query_embedding=vector)
        finally:
            search_slots.release()
    @router.get("/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "mode": "public", "areas": [a.name for a in published_areas], "doc_count": sum(a.doc_count for a in published_areas), "chunk_count": len(chunks), "embeddings_active": any(bool(c.embedding) for c in chunks), "provider": settings["provider"], "model": settings["model"], "quota_scope": getattr(quota_check, "scope", "custom")}
    @router.get("/meta", dependencies=[Depends(admit)])
    def meta(area: str | None = None) -> dict[str, object]:
        return build_public_catalog(published_areas, _filter_area_chunks(chunks, area), url_template, safe_public_url)

    @router.get("/search", dependencies=[Depends(admit)])
    def search(request: Request, q: str = Query(default="", max_length=500), area: str | None = None, tag: str | None = None, doc_id: str | None = None, subfolder: str | None = None, top_k: int = 5) -> dict[str, object]:
        routed = route_intent(q, top_k=max(1, min(10, top_k)), retrieval_mode="hybrid", rrf_k=60)
        scoped = [c for c in _filter_area_chunks(chunks, area) if matches_scope(c, doc_id, subfolder)]
        query = contracts.SearchQuery(query=str(routed["routed_query"]), tag_filter=tag, doc_id=doc_id, subfolder=subfolder, top_k=min(10, int(str(routed["top_k"]))), retrieval_mode="hybrid", rrf_k=int(str(routed["rrf_k"])))
        results = run_search(query, scoped, request)
        return {"query": q, "area": area, "is_knowledge_gap": bool(q.strip() and not results), "results": _serialize_results(results), "rag_config": {"top_k": query.top_k, "rrf_k": query.rrf_k, "router_label": routed["label"], "intent": routed["intent"]}}

    @router.post("/ask", dependencies=[Depends(admit)])
    def ask(payload: contracts.PublicAskRequest, request: Request) -> JSONResponse:
        history = [(turn.query, turn.answer) for turn in payload.history[-3:]]
        routed = route_intent(payload.query, history=history, top_k=payload.top_k, retrieval_mode="hybrid", rrf_k=60)
        scoped = [c for c in _filter_area_chunks(chunks, payload.area, payload.areas) if matches_scope(c, payload.doc_id, payload.subfolder) and not is_navigation(c)]
        query = contracts.SearchQuery(query=str(routed["routed_query"]), tag_filter=payload.tag, doc_id=payload.doc_id, subfolder=payload.subfolder, top_k=min(8, int(str(routed["top_k"]))), retrieval_mode="hybrid", rrf_k=int(str(routed["rrf_k"])))
        visitor = public_proxy.client_ip(request, trust_proxy, trusted_hops, trusted_nets)
        text = payload.query + "".join(q + a for q, a in history)
        provider = str(settings["provider"])
        embed = bool(embed_provider and query.query.strip() and any(c.embedding for c in scoped))
        denied = None
        if embed:
            embed_cost = estimate_fn(query.query, provider=embed_provider, output_tokens=0)[1] if embed_provider != "ollama" else 0.0
            answer_cost = estimate_fn(text + " " * (4000 + max_passage_bytes * query.top_k), provider=provider, output_tokens=1024, output_cap=1024)[1]
            denied = quota_check(visitor, embed_cost + answer_cost)
        results = run_search(query, scoped, request, reserved=embed and denied is None)
        if not results:
            gap = contracts.TutorResponse(answer="No matching passages were found in the published knowledge base for this question.", cited_titles=[], knowledge_gap_detected=True, recommended_topics=[])
            return JSONResponse({"query": payload.query, "fallback_mode": None, "limit_notice": None, "tutor": gap.model_dump(), "citations": [], "results": [], "rag_config": {"router_label": routed["label"], "intent": routed["intent"]}})
        bounded_results = public_prompt.bounded_results(results)
        if not embed:
            prompt = text + " " * (4000 + public_prompt.evidence_bytes([r.chunk for r in bounded_results]))
            denied = quota_check(visitor, estimate_fn(prompt, provider=provider, output_tokens=1024, output_cap=1024)[1])
        if denied:
            return JSONResponse({"query": payload.query, "fallback_mode": "search_only", "limit_notice": denied, "tutor": None, "citations": [], "results": _serialize_results(results), "rag_config": {"router_label": routed["label"], "intent": routed["intent"]}}, headers={"X-Realm-Fallback": "quota_limit", "Cache-Control": "no-store"})
        tutor_cfg = contracts.TutorConfig.model_validate({"provider": settings["provider"], "model": settings["model"], "reasoning_effort": settings["reasoning_effort"], "daily_cloud_request_limit": int(str(settings["global_daily"])), "daily_budget_usd_limit": float(str(settings["global_usd"]))})
        if not ai_slots.acquire(blocking=False):
            return JSONResponse({"query": payload.query, "fallback_mode": "search_only", "limit_notice": "Public AI is busy right now. Showing instant search results instead.", "tutor": None, "citations": [], "results": _serialize_results(results), "rag_config": {"router_label": routed["label"], "intent": routed["intent"]}}, headers={"X-Realm-Fallback": "busy", "Cache-Control": "no-store"})
        try:
            answer = tutor_fn(payload.query, bounded_results, tutor_cfg, history=history)
        finally:
            ai_slots.release()
        return JSONResponse({"query": payload.query, "fallback_mode": None, "limit_notice": None, "tutor": answer.model_dump(), "citations": _citation_links(answer.cited_titles, results), "results": _serialize_results(results), "rag_config": {"router_label": routed["label"], "intent": routed["intent"]}}, headers={"Cache-Control": "no-store"})
    @router.get("/graph", dependencies=[Depends(admit)])
    def graph(area: str | None = None) -> dict[str, object]:
        nodes, links = [], []
        for item in [a for a in published_areas if not area or a.name == area]:
            area_nodes, area_links = area_graph(item, [c for c in chunks if c.area == item.name], url_template=url_template)
            for node in area_nodes:
                if "url" in node:
                    node["url"] = safe_public_url(str(node["url"]))
            nodes.extend(area_nodes)
            links.extend(area_links)
        return {"nodes": nodes, "links": links, "areas": [a.model_dump() for a in published_areas if not area or a.name == area]}

    return router
