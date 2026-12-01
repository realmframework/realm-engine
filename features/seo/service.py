"""Workspace-scoped SEO/AEO/GEO Studio persistence, analysis orchestration & Work Board push."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from core import json_store as js
from core import seo_contracts as sc
from core.work_contracts import WorkBoardState, WorkTask
from features.seo import analyzer, fetcher, generators


def seo_store_path(root: Path, area: str) -> Path:
    return js.area_store_path(area or "knowledge_base", "seo_studio.json", root)
def load_state(root: Path, area: str) -> sc.SeoStudioState:
    path = seo_store_path(root, area)
    with js.store_lock(path):
        return js.load_model_json(path, sc.SeoStudioState, sc.SeoStudioState)
def _mutate_state(root: Path, area: str, fn: Callable[[sc.SeoStudioState], None]) -> sc.SeoStudioState:
    path = seo_store_path(root, area)
    with js.store_lock(path):
        state = js.load_model_json(path, sc.SeoStudioState, sc.SeoStudioState)
        fn(state)
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(state, path, sc.SeoStudioState)
def get_overview(root: Path, area: str, *, strict_local_only: bool = False) -> dict[str, object]:
    safe_area = area or "knowledge_base"
    state = load_state(root, safe_area)
    avg = round(sum(a.overall_score for a in state.audits) / len(state.audits)) if state.audits else 0
    return {
        "area": safe_area, "strict_local_only": strict_local_only,
        "site_profile": state.site_profile.model_dump(),
        "briefs": [b.model_dump() for b in state.briefs],
        "audits": [a.model_dump() for a in state.audits],
        "llms_txt": generators.build_llms_txt(state.site_profile, state.briefs),
        "robots_snippet": generators.build_robots_ai_snippet(allow_search=True, allow_training=False),
        "stats": {"audit_count": len(state.audits), "brief_count": len(state.briefs), "avg_overall": avg},
    }


def run_audit(root: Path, area: str, req: sc.SeoAnalyzeRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    raw_html, url, source_mode = req.raw_html, req.url.strip(), req.source_mode
    ai_crawlers: list[sc.AiBotRule] = []
    has_llms_txt: bool | None = None
    if req.fetch_live:
        if strict_local_only:
            raise PermissionError("Live URL fetching is blocked while Local-Only Lock is ON. Paste HTML/Markdown for 100% offline auditing.")
        if not url:
            raise ValueError("Provide a public https:// URL to fetch.")
        fetched = fetcher.fetch_live_page_and_ai_signals(url)
        url, raw_html = str(fetched["final_url"]), str(fetched["raw_html"])
        robots_raw = fetched["robots_txt"]
        ai_crawlers = fetcher.parse_ai_crawler_rules(robots_raw if isinstance(robots_raw, str) else None)
        has_llms_txt = fetched["has_llms_txt"] if isinstance(fetched["has_llms_txt"], bool) else None
        source_mode = "live_url"
    elif not raw_html.strip() and not req.markdown_text.strip():
        raise ValueError("Provide HTML or Markdown content (or enable Live URL fetch).")

    res = analyzer.analyze_content(raw_html=raw_html, markdown_text=req.markdown_text, url=url, target_keyword=req.target_keyword, ai_crawlers=ai_crawlers, has_llms_txt=has_llms_txt)
    snap = sc.SeoAuditSnapshot(
        id=js.new_id("aud"), audited_at=js.utc_now(), source_mode=source_mode, url=url[:500],
        title=str(res["title"]), target_keyword=req.target_keyword.strip()[:120],
        seo_score=int(str(res["seo_score"])), aeo_score=int(str(res["aeo_score"])),
        geo_score=int(str(res["geo_score"])), overall_score=int(str(res["overall_score"])),
        word_count=int(str(res["word_count"])), metrics=res["metrics"],  # type: ignore[arg-type]
        findings=res["findings"], ai_crawlers=ai_crawlers, has_llms_txt=has_llms_txt,  # type: ignore[arg-type]
    )
    if req.save_snapshot:
        _mutate_state(root, area, lambda st: setattr(st, "audits", [snap, *st.audits][:30]))
    return {"audit": snap.model_dump(), "overview": get_overview(root, area, strict_local_only=strict_local_only)}


def delete_audit(root: Path, area: str, audit_id: str, *, strict_local_only: bool = False) -> dict[str, object]:
    def _del(st: sc.SeoStudioState) -> None:
        if not any(a.id == audit_id for a in st.audits):
            raise KeyError(f"Audit not found: {audit_id}")
        st.audits = [a for a in st.audits if a.id != audit_id]
    _mutate_state(root, area, _del)
    return get_overview(root, area, strict_local_only=strict_local_only)
def upsert_brief(root: Path, area: str, req: sc.BriefUpsertRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    saved: list[sc.ContentBrief] = []
    def _upsert(st: sc.SeoStudioState) -> None:
        now = js.utc_now()
        prev = next((b for b in st.briefs if req.id and b.id == req.id.strip().upper()), None)
        bid = prev.id if prev else f"SEO-{st.next_seq:03d}"
        if prev is None:
            st.next_seq += 1
        brief = sc.ContentBrief(
            id=bid, title=req.title.strip(), target_keyword=req.target_keyword.strip(),
            secondary_keywords=[k.strip() for k in req.secondary_keywords if k.strip()][:20],
            intent=req.intent, target_questions=[q.strip() for q in req.target_questions if q.strip()][:20],
            target_entities=[e.strip() for e in req.target_entities if e.strip()][:20],
            target_url=req.target_url.strip(), status=req.status, linked_tasks=prev.linked_tasks if prev else [],
            notes=req.notes.strip(), created_at=prev.created_at if prev else now, updated_at=now,
        )
        st.briefs = [brief if b.id == bid else b for b in st.briefs] if prev else [brief, *st.briefs][:300]
        saved.append(brief)
    _mutate_state(root, area, _upsert)
    return {"brief": saved[0].model_dump(), "overview": get_overview(root, area, strict_local_only=strict_local_only)}
def patch_brief_status(root: Path, area: str, brief_id: str, status: sc.BriefStatus, *, strict_local_only: bool = False) -> dict[str, object]:
    def _patch(st: sc.SeoStudioState) -> None:
        if not any(b.id == brief_id for b in st.briefs):
            raise KeyError(f"Brief not found: {brief_id}")
        now = js.utc_now()
        st.briefs = [b.model_copy(update={"status": status, "updated_at": now}) if b.id == brief_id else b for b in st.briefs]
    _mutate_state(root, area, _patch)
    return get_overview(root, area, strict_local_only=strict_local_only)
def delete_brief(root: Path, area: str, brief_id: str, *, strict_local_only: bool = False) -> dict[str, object]:
    def _del(st: sc.SeoStudioState) -> None:
        if not any(b.id == brief_id for b in st.briefs):
            raise KeyError(f"Brief not found: {brief_id}")
        st.briefs = [b for b in st.briefs if b.id != brief_id]
    _mutate_state(root, area, _del)
    return get_overview(root, area, strict_local_only=strict_local_only)
def update_site_profile(root: Path, area: str, req: sc.SiteProfileUpdateRequest, *, strict_local_only: bool = False) -> dict[str, object]:
    prof = sc.SeoSiteProfile(
        site_name=req.site_name.strip(), base_url=req.base_url.strip(), tagline=req.tagline.strip(),
        author_name=req.author_name.strip(),
        brand_entities=[e.strip() for e in req.brand_entities if e.strip()][:24],
        key_pages=[p.strip() for p in req.key_pages if p.strip()][:30],
    )
    _mutate_state(root, area, lambda st: setattr(st, "site_profile", prof))
    return get_overview(root, area, strict_local_only=strict_local_only)


def push_brief_to_work_board(root: Path, area: str, brief_id: str, *, strict_local_only: bool = False) -> dict[str, object]:
    safe_area = area or "knowledge_base"
    brief = next((b for b in load_state(root, safe_area).briefs if b.id == brief_id), None)
    if brief is None:
        raise KeyError(f"Brief not found: {brief_id}")
    board_path = js.area_store_path(safe_area, "work_board.json", root)
    now, tid = js.utc_now(), js.new_id("tsk")
    lines = [f"Target Keyword: {brief.target_keyword} ({brief.intent})"]
    if brief.target_questions:
        lines += ["", "AEO Questions to Answer:", *[f"- {q}" for q in brief.target_questions]]
    if brief.target_entities:
        lines += ["", f"GEO Entities: {', '.join(brief.target_entities)}"]
    task = WorkTask(id=tid, title=f"[{brief.id}] {brief.title}"[:200], description="\n".join(lines)[:4000], column_id="todo", priority="medium", tags=[brief.id, "seo", brief.intent][:16], created_at=now, updated_at=now)
    with js.store_lock(board_path):
        board = js.load_model_json(board_path, WorkBoardState, WorkBoardState)
        board.tasks = [task, *board.tasks][:2000]
        board_path.parent.mkdir(parents=True, exist_ok=True)
        js.save_model_json(board, board_path, WorkBoardState)
    _mutate_state(root, safe_area, lambda st: setattr(st, "briefs", [b.model_copy(update={"linked_tasks": [*b.linked_tasks, tid][:20], "updated_at": now}) if b.id == brief_id else b for b in st.briefs]))
    return {"task_id": tid, "overview": get_overview(root, safe_area, strict_local_only=strict_local_only)}
