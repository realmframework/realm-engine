"""Aggregate UI-local FastAPI routers so app.py stays concise as the composition root."""

from collections.abc import Callable, Mapping
from pathlib import Path

from fastapi import APIRouter, Header
from fastapi.responses import FileResponse, HTMLResponse

from core import contracts
from core.version import APP_VERSION
from features.ui import (
    agent_builder_routes,
    appearance_routes,
    area_routes,
    audio_routes,
    backup_routes,
    budget_routes,
    chat_routes,
    compliance_routes,
    document_routes,
    hardware,
    model_routes,
    power_routes,
    privacy,
    query_routes,
    study_routes,
    template,
    workspace,
    workspace_templates,
)


def build_shell_router(
    get_config: Callable[[], contracts.WorkspaceConfig],
    get_index: Callable[[], list[contracts.KnowledgeChunk]],
    static_dir: Path,
    discover_models_fn: Callable[[list[str]], Mapping[str, object]],
    list_provider_models_fn: Callable[[contracts.ProviderName, str | None], list[str]],
) -> APIRouter:
    router = APIRouter()

    @router.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        return FileResponse(static_dir / "favicon.ico")

    @router.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "mode": "local", "version": APP_VERSION}

    @router.get("/", response_class=HTMLResponse)
    def home() -> HTMLResponse:
        return HTMLResponse(content=template.HTML_PAGE)

    @router.get("/api/system-status")
    def get_system_status() -> dict[str, object]:
        st, hw = workspace.probe_system_status(get_index()), hardware.hardware_advice()
        raw = st.get("ollama_models")
        return {**st, **hw, **discover_models_fn([str(m) for m in raw] if isinstance(raw, list) else [])}

    @router.get("/api/models")
    def api_models(provider: contracts.ProviderName = "ollama", x_api_key: str | None = Header(default=None, alias="x-api-key")) -> dict[str, object]:
        privacy.require_local(get_config(), provider)
        models = list_provider_models_fn(provider, x_api_key)
        return {"provider": provider, "models": models, "chat_models": models}

    return router


def build_ui_routers(
    *,
    get_config: Callable[[], contracts.WorkspaceConfig],
    set_config: Callable[[contracts.WorkspaceConfig], None],
    activate_workspace: Callable[[contracts.WorkspaceConfig], dict[str, object]],
    get_index: Callable[[], list[contracts.KnowledgeChunk]],
    reindex: Callable[[Path], list[contracts.KnowledgeChunk]],
    cloud_guard: object,
    deps: dict[str, object],
) -> tuple[APIRouter, ...]:
    audio_routes.privacy_config, audio_routes.cloud_admission = get_config, cloud_guard  # type: ignore[assignment]
    return (
        appearance_routes.build_router(get_config, set_config),
        agent_builder_routes.build_router(get_config, deps["stream_messages"]),  # type: ignore[arg-type]
        backup_routes.build_router(get_config, activate_workspace),
        workspace_templates.build_router(get_config, activate_workspace),
        model_routes.build_router(get_config, deps["reset_ollama"]),  # type: ignore[arg-type]
        audio_routes.router,
        chat_routes.build_router(get_config, deps["convert_bytes"], deps["stream_messages"], deps["inspect_anon"]),  # type: ignore[arg-type]
        document_routes.build_router(get_config, reindex, deps["convert_bytes"], deps["inspect_anon"], deps["anon_slug"]),  # type: ignore[arg-type]
        area_routes.build_router(get_config, activate_workspace, get_index, deps["ingest_dir"]),  # type: ignore[arg-type]
        query_routes.build_router(get_config, get_index, deps["route_intent"], deps["hybrid_search"], deps["embedder"], deps["run_tutor"], deps["stream_tutor"]),  # type: ignore[arg-type]
        compliance_routes.build_router(get_config, get_index, reindex, deps["inspect_anon"], deps["hybrid_search"]),  # type: ignore[arg-type]
        budget_routes.build_router(get_config, deps["budget_snapshot"], deps["reset_budget"], deps["verify_key"]),  # type: ignore[arg-type]
        power_routes.build_router(get_config, get_index, reindex),
        study_routes.build_router(get_config, get_index, deps["stream_messages"]),  # type: ignore[arg-type]
    )
