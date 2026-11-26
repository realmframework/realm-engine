"""Active-area upload and guide mutation routes."""

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from core import contracts
from core.db import atomic_write_text
from core.file_types import (
    EDITABLE_TEXT_EXTENSIONS,
)
from core.linked_vaults import is_linked_vault
from features.ui import (
    file_ops_routes,
    folder_routes,
    guide_edit_routes,
    native_import_routes,
    preview_routes,
    route_helpers,
    selection,
    upload_routes,
    workspace,
)


def build_router(
    config: Callable[[], contracts.WorkspaceConfig],
    reindex: Callable[[Path], list[contracts.KnowledgeChunk]],
    convert: Callable[[str, bytes, list[str] | None], str],
    inspect: Callable[[str, str], dict[str, object]],
    slug: Callable[[str, str], str],
) -> APIRouter:
    router = APIRouter()

    @router.post("/api/guides/{doc_id:path}/anonymize")
    def anonymize_guide(doc_id: str, request: Request) -> dict[str, object]:
        with workspace.STATE_LOCK:
            active = config()
            workspace.require_area(request, active)
            area_slug = route_helpers.guide_area_slug(active, doc_id)
            if is_linked_vault(area_slug, workspace.REPO_ROOT):
                raise HTTPException(status_code=403, detail="Linked folders are read-safe — anonymization cannot modify external files on disk.")
            target, local_id = workspace.resolve_selected_guide(active, doc_id)
            selection.assert_guide_not_excluded(active, area_slug, local_id)
            path = workspace.resolve_guide_file(target, local_id)
            if path.suffix.lower() not in EDITABLE_TEXT_EXTENSIONS:
                raise HTTPException(status_code=400, detail="Only text, Markdown, and source-code files can be anonymized in place.")
            report = contracts.AnonymizationReport.model_validate(inspect(path.read_text(encoding="utf-8", errors="replace"), path.name))
            atomic_write_text(path, report.scrubbed_text)
            reindex(target)
            return {"doc_id": doc_id, "redacted_count": report.total_redacted}

    @router.delete("/api/guides/{doc_id:path}")
    def delete_guide(doc_id: str, request: Request) -> dict[str, object]:
        with workspace.STATE_LOCK:
            active = config()
            workspace.require_area(request, active)
            area_slug = route_helpers.guide_area_slug(active, doc_id)
            if is_linked_vault(area_slug, workspace.REPO_ROOT):
                raise HTTPException(status_code=403, detail="Linked folders are read-safe — unlink the folder instead of deleting files on disk.")
            target, local_id = workspace.resolve_selected_guide(active, doc_id)
            selection.assert_guide_not_excluded(active, area_slug, local_id)
            workspace.resolve_guide_file(target, local_id).unlink()
            reindex(target)
            return {"doc_id": doc_id, "deleted": True}

    for sub in (
        upload_routes.build_router(config, reindex, convert, inspect, slug),
        preview_routes.build_router(config, convert, inspect),
        folder_routes.build_router(config, reindex),
        file_ops_routes.build_router(config, reindex),
        guide_edit_routes.build_router(config, reindex),
        native_import_routes.build_router(config, reindex, convert, inspect, slug),
    ):
        router.include_router(sub)
    return router
