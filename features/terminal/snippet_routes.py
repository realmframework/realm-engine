"""FastAPI sub-router for 1-click Terminal Command Bookmarks / Snippets."""

from fastapi import APIRouter, HTTPException

from core import terminal_snippets


def build_router() -> APIRouter:
    router = APIRouter(prefix="/api/terminal/snippets", tags=["terminal_snippets"])

    @router.get("")
    def get_snippets() -> dict[str, object]:
        try:
            return {"snippets": terminal_snippets.list_snippets()}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("")
    def post_snippet(payload: terminal_snippets.TerminalSnippetUpsert) -> dict[str, object]:
        try:
            item, items = terminal_snippets.upsert_snippet(payload)
            return {"snippet": item, "snippets": items}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/{snippet_id}")
    def del_snippet(snippet_id: str) -> dict[str, object]:
        try:
            return {"snippets": terminal_snippets.delete_snippet(snippet_id)}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
