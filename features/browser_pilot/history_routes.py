"""Owner-only removal of saved visits in the active workspace."""

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from core.browser_contracts import BrowserHistoryDeleteRequest, BrowserHistoryItem
from core.contracts import WorkspaceConfig
from core.json_store import require_area_header
from features.browser_pilot.service import remove_history


def build_router(root: Callable[[], Path], config: Callable[[], WorkspaceConfig]) -> APIRouter:
    router = APIRouter()

    def remove(request: Request, url: str | None = None) -> list[BrowserHistoryItem]:
        active = config()
        require_area_header(request, active)
        try:
            return remove_history(root(), active.knowledge_dir, url)
        except (ValueError, OSError) as exc:
            raise HTTPException(status_code=400, detail="Could not change browser history.") from exc

    @router.post("/history/remove")
    def remove_visit(request: Request, payload: BrowserHistoryDeleteRequest) -> list[BrowserHistoryItem]:
        return remove(request, payload.url)

    @router.delete("/history")
    def clear_visits(request: Request) -> list[BrowserHistoryItem]:
        return remove(request)

    return router
