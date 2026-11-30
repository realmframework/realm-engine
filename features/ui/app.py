import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from core import ai_stream, contracts, http_guard, runtime, version
from features.a2a import router as a2a_router
from features.agent_harness import router as harness_router
from features.browser_pilot import router as browser_router
from features.browser_pilot import service as browser_service
from features.channels import router as channels_router
from features.copilot import router as copilot_router
from features.creator_packs import router as creator_packs_router
from features.finance import router as finance_router
from features.focus import router as focus_router
from features.health import router as health_router
from features.impact_ledger import router as impact_router
from features.ingestion import anonymizer, converters, embedder
from features.ingestion import service as ingestion_svc
from features.local_ai import router as local_ai_router
from features.mcp_hub import router as mcp_hub_router
from features.mcp_hub import service as mcp_hub_service
from features.memory import heartbeat as memory_heartbeat
from features.memory import router as memory_router
from features.modules import router as modules_router
from features.modules import service as modules_service
from features.programming import router as programming_router
from features.requirements import router as requirements_router
from features.routines import router as routines_router
from features.routines import service as routines_service
from features.search import service as search_service
from features.search.router import route_query_intent
from features.seo import router as seo_router
from features.skills import router as skills_router
from features.slides import router as slides_router
from features.slides import service as slides_service
from features.social import atomizer as social_atomizer
from features.social import router as social_router
from features.terminal import router as terminal_router
from features.terminal import service as terminal_service
from features.tutor_agent import budget, key_verify, providers, streaming, tool_calling
from features.tutor_agent.catalog_fetch import fetch_catalog_models
from features.tutor_agent.models_discovery import discover_models
from features.tutor_agent.service import ask_tutor as run_tutor
from features.ui import deps_bundle as ui_deps
from features.work_board import router as work_board_router
from features.work_board import service as work_board_service
from features.workflows import engine as workflow_engine
from features.workflows import router as workflow_router

workspace, embed_text, ingest_directory, list_provider_models, stream_messages_events, stream_tutor_events = ui_deps.workspace, embedder.embed_text, ingestion_svc.ingest_directory, providers.list_provider_models, streaming.stream_messages_events, streaming.stream_tutor_events
STATIC_DIR, AUTO_EMBED = runtime.bundle_root() / "features" / "ui" / "static", os.environ.get("REALM_AUTO_EMBED", "1").strip().lower() not in {"0", "false", "no"}
WORKSPACE_CONFIG, INDEX, _INDEX_KEY = ui_deps.startup.load_local_config(), [], None
hybrid_search, (local_search, _clear_local_search) = search_service.hybrid_search, search_service.prepare_local_search(lambda: INDEX)
def _load_area(target: Path, active: contracts.WorkspaceConfig | None = None) -> list[contracts.KnowledgeChunk]:
    return ui_deps.ui_routers.load_area_chunks(target, workspace.REPO_ROOT, auto_embed=AUTO_EMBED and ai_stream.is_local_policy_satisfied(active or WORKSPACE_CONFIG, "ollama"), ingest_dir=ingest_directory, hydrate_embeddings=embedder.hydrate_embeddings, default_embed_model=embedder.DEFAULT_EMBED_MODEL, on_hydrated=lambda: _invalidate_index({}))
def _reindex(target_dir: Path) -> list[contracts.KnowledgeChunk]:
    global INDEX, _INDEX_KEY
    INDEX = ui_deps.selection.merge(WORKSPACE_CONFIG, workspace.REPO_ROOT, _load_area) if len(WORKSPACE_CONFIG.active_dirs) > 1 else ui_deps.selection.filter_chunks(_load_area(target_dir), WORKSPACE_CONFIG.knowledge_dir, WORKSPACE_CONFIG)
    _INDEX_KEY = (str(workspace.REPO_ROOT), tuple(WORKSPACE_CONFIG.active_dirs), id(INDEX))
    return INDEX
def get_index() -> list[contracts.KnowledgeChunk]:
    with workspace.STATE_LOCK:
        if not WORKSPACE_CONFIG.active_dirs:
            return []
        if len(WORKSPACE_CONFIG.active_dirs) > 1:
            try:
                ui_deps.selection.paths(WORKSPACE_CONFIG, workspace.REPO_ROOT)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        if INDEX or _INDEX_KEY == (str(workspace.REPO_ROOT), tuple(WORKSPACE_CONFIG.active_dirs), id(INDEX)):
            return INDEX
        try:
            target = workspace.resolve_safe_knowledge_dir(WORKSPACE_CONFIG.knowledge_dir, create=False)
        except (HTTPException, ValueError):
            return []
        return _reindex(target)
def activate_workspace(config: contracts.WorkspaceConfig) -> dict[str, object]:
    global INDEX, _INDEX_KEY
    with workspace.STATE_LOCK:
        try:
            chunks = [] if not config.active_dirs else (ui_deps.selection.merge(config, workspace.REPO_ROOT, lambda directory: _load_area(directory, config)) if len(config.active_dirs) > 1 else ui_deps.selection.filter_chunks(_load_area(workspace.resolve_safe_knowledge_dir(config.knowledge_dir, create=True), config), config.knowledge_dir, config))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        workspace.save_workspace_config(config)
        _set_workspace_config(config)
        INDEX, _INDEX_KEY = chunks, (str(workspace.REPO_ROOT), tuple(config.active_dirs), id(chunks))
        return workspace.build_workspace_payload(config, chunks)
def _set_workspace_config(config: contracts.WorkspaceConfig) -> None:
    global WORKSPACE_CONFIG
    closing_browser, WORKSPACE_CONFIG = config.strict_local_only and not WORKSPACE_CONFIG.strict_local_only, config
    if closing_browser:
        browser_service.close_session()
def _invalidate_index(_changes: dict[str, list[str]]) -> None:
    global INDEX, _INDEX_KEY
    with workspace.STATE_LOCK:
        INDEX, _INDEX_KEY = [], None
        _clear_local_search()
def build_public_app(data_dir: Path | None = None, quota_check: ui_deps.public_rate_limit.QuotaChecker | None = None) -> FastAPI:
    return ui_deps.public_config.build_public_fastapi(lambda d: ingest_directory(d, read_only=True), route_query_intent, hybrid_search, lambda *a, **kw: embed_text(*a, **kw), lambda *a, **kw: run_tutor(*a, skip_local_budget=True, public_mode=True, **kw), budget.estimate_usage, data_dir=data_dir, quota_check=quota_check, hydrate=embedder.hydrate_embeddings, prepare_search=lambda chunks: search_service.prepare_public_search(chunks, hybrid_search))
def _build_local_app() -> FastAPI:
    model_router, model_tick = ui_deps.model_catalog_routes.build_catalog(lambda: WORKSPACE_CONFIG, key_verify.model_discovery_target, fetch_catalog_models)
    cloud_guard = ui_deps.cloud_access.build_guard(lambda: WORKSPACE_CONFIG, budget.check_and_record_budget, budget.estimate_usage)
    wf_cbs = lambda cfg: ui_deps.workflow_bridge.build_workflow_callbacks(cfg, get_index, _reindex, local_search, stream_messages_events, cloud_guard, slides_service.export_deck_bytes, work_board_service.add_tasks_from_text, impact_router.log_workflow_impact, social_atomize=lambda t, b, p: social_atomizer.atomize_sync(workspace.REPO_ROOT, cfg.knowledge_dir or "knowledge_base", t, b, p), mcp_reviewed_tool=lambda sid, tn, args, target: str(mcp_hub_service.invoke_tool_guarded(workspace.REPO_ROOT, sid, tn, args, approved=True, local_only=WORKSPACE_CONFIG.strict_local_only, expected_target=target).get("result") or "ok"), mcp_target=lambda sid: mcp_hub_service.describe_target(workspace.REPO_ROOT, sid))  # noqa: E731
    async def _bg_tick() -> None:
        cbs = wf_cbs(WORKSPACE_CONFIG)
        await workflow_engine.tick_scheduled_workflows(WORKSPACE_CONFIG, cbs, workspace.REPO_ROOT)
        await routines_service.tick_scheduled_routines(WORKSPACE_CONFIG, stream_messages_events, search_fn=lambda q: str(cbs["vault_search"](q, 5)), save_note_fn=lambda title, md: str(cbs["save_guide"](title, md, "routines")), root=workspace.REPO_ROOT)  # type: ignore[operator]
        memory_heartbeat.run_heartbeat(workspace.REPO_ROOT, WORKSPACE_CONFIG.knowledge_dir, work_enabled=modules_service.is_module_enabled(workspace.REPO_ROOT, "work_os"), health_enabled=modules_service.is_module_enabled(workspace.REPO_ROOT, "health_vitality"))
    local = FastAPI(title="REALM Engine", version=version.APP_VERSION, lifespan=ui_deps.startup.area_lifespan(converters.repair_directory_topics, _invalidate_index, lambda: WORKSPACE_CONFIG, _bg_tick, (terminal_service.close_all_sessions, browser_service.close_session, harness_router.cleanup_worktrees), model_tick))
    local.include_router(model_router)
    http_guard.install_safe_error_handlers(local)
    local.add_middleware(ui_deps.upload_guard.upload_body_guard)
    local.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    b_bridge = browser_router.build_agent_bridge(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: WORKSPACE_CONFIG.strict_local_only, lambda: modules_service.is_module_enabled(workspace.REPO_ROOT, "browser_pilot"))
    deps: dict[str, object] = {"stream_messages": stream_messages_events, "reset_ollama": embedder.reset_ollama_status, "convert_bytes": converters.convert_bytes_to_markdown, "inspect_anon": anonymizer.inspect_anonymization, "anon_slug": anonymizer.anonymize_slug, "ingest_dir": ingest_directory, "route_intent": route_query_intent, "hybrid_search": local_search, "embedder": ui_deps.cloud_access.build_embedder(lambda *a, **kw: embed_text(*a, **kw), cloud_guard), "run_tutor": lambda *args, **kwargs: run_tutor(*args, **kwargs), "stream_tutor": stream_tutor_events, "budget_snapshot": budget.budget_snapshot, "reset_budget": budget.reset_budget, "verify_key": key_verify.verify_provider_key, "call_tools": tool_calling.call_model_with_tools, "browser_bridge": b_bridge}
    doc_reader = lambda d: "\n\n".join(c.content for c in get_index() if c.doc_id == d or c.title == d)[:8000]  # noqa: E731
    routers = (
        ui_deps.ui_routers.build_shell_router(lambda: WORKSPACE_CONFIG, get_index, STATIC_DIR, lambda m: discover_models(m), lambda p, k: list_provider_models(p, k)),
        *ui_deps.ui_routers.build_ui_routers(get_config=lambda: WORKSPACE_CONFIG, set_config=_set_workspace_config, activate_workspace=activate_workspace, get_index=get_index, reindex=_reindex, cloud_guard=cloud_guard, deps=deps),
        slides_router.build_router(ui_deps.slides_source.build_source_resolver(lambda: WORKSPACE_CONFIG, get_index), lambda: workspace.REPO_ROOT),
        work_board_router.build_router(lambda: WORKSPACE_CONFIG, ui_deps.work_bridge.build_work_source_resolver(lambda: WORKSPACE_CONFIG, get_index), stream_messages_events, ui_deps.work_bridge.build_work_vault_sync(lambda: WORKSPACE_CONFIG, _reindex), lambda: workspace.REPO_ROOT),
        impact_router.build_router(lambda: WORKSPACE_CONFIG, stream_messages_events, lambda a: work_board_service.project_name_map(a, workspace.REPO_ROOT), lambda: workspace.REPO_ROOT),
        focus_router.build_router(lambda: WORKSPACE_CONFIG, stream_messages_events, lambda a, lbl, mins, pid, tid, nt: impact_router.log_focus_time(a, workspace.REPO_ROOT, lbl, mins, pid, tid, nt), lambda a: work_board_service.open_task_summaries(a, workspace.REPO_ROOT), lambda a, blks: work_board_service.schedule_focus_events(a, list(blks), workspace.REPO_ROOT), lambda: workspace.REPO_ROOT),
        workflow_router.build_router(lambda: WORKSPACE_CONFIG, wf_cbs, lambda: workspace.REPO_ROOT),
        copilot_router.build_router(lambda: WORKSPACE_CONFIG, stream_messages_events, lambda: workspace.REPO_ROOT, call_tools=tool_calling.call_model_with_tools, browser_bridge=b_bridge),
        local_ai_router.build_router(lambda: workspace.REPO_ROOT),
        modules_router.build_router(lambda: workspace.REPO_ROOT),
        memory_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: modules_service.is_module_enabled(workspace.REPO_ROOT, "work_os"), lambda: modules_service.is_module_enabled(workspace.REPO_ROOT, "health_vitality")),
        routines_router.build_router(lambda: WORKSPACE_CONFIG, stream_messages_events, lambda: workspace.REPO_ROOT, lambda cfg: (lambda q: str(wf_cbs(cfg)["vault_search"](q, 5))), lambda cfg: (lambda t, md: str(wf_cbs(cfg)["save_guide"](t, md, "routines")))),  # type: ignore[operator]
        skills_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir),
        mcp_hub_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.strict_local_only),
        a2a_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: WORKSPACE_CONFIG.active_agent, ui_deps.workflow_bridge.build_a2a_llm_runner(lambda: WORKSPACE_CONFIG, stream_messages_events), lambda: WORKSPACE_CONFIG.strict_local_only),
        creator_packs_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir),
        health_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir),
        requirements_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir),
        seo_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: WORKSPACE_CONFIG.strict_local_only),
        programming_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: ui_deps.route_helpers.safe_terminal_cwd(WORKSPACE_CONFIG, workspace.resolve_safe_knowledge_dir, workspace.REPO_ROOT), lambda: WORKSPACE_CONFIG.strict_local_only),
        browser_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: WORKSPACE_CONFIG.strict_local_only, lambda: WORKSPACE_CONFIG, stream_messages_events),
        channels_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG.knowledge_dir, lambda: WORKSPACE_CONFIG.strict_local_only),
        social_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG, stream_messages_events, doc_reader, work_board_service.add_tasks_from_text),
        finance_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG, doc_reader, lambda a: impact_router.total_tracked_hours(a, workspace.REPO_ROOT)),
        harness_router.build_router(lambda: workspace.REPO_ROOT, lambda: WORKSPACE_CONFIG, _set_workspace_config, workspace.save_workspace_config, lambda: ui_deps.route_helpers.safe_terminal_cwd(WORKSPACE_CONFIG, workspace.resolve_safe_knowledge_dir, workspace.REPO_ROOT), tool_calling.call_model_with_tools, {"vault_search": lambda query="", top_k=5: str(wf_cbs(WORKSPACE_CONFIG)["vault_search"](query, int(top_k))), "mcp_target": lambda sid="": mcp_hub_service.describe_target(workspace.REPO_ROOT, str(sid)), "mcp_tool": lambda server_id="", tool_name="", arguments=None, expected_target=None: str(mcp_hub_service.invoke_tool_guarded(workspace.REPO_ROOT, str(server_id), str(tool_name), dict(arguments or {}), approved=True, local_only=WORKSPACE_CONFIG.strict_local_only, expected_target=expected_target).get("result") or "ok")}, _reindex),  # type: ignore[operator]
        terminal_router.build_router(lambda: ui_deps.route_helpers.safe_terminal_cwd(WORKSPACE_CONFIG, workspace.resolve_safe_knowledge_dir, workspace.REPO_ROOT)),
    )
    for router in routers:
        local.include_router(router)
    return local
app = build_public_app() if runtime.app_mode() == "public" else _build_local_app()
