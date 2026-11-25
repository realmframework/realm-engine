"""FastAPI sub-router for the Built-In Browser local Password / Login Vault & 1-click Autofill."""

from fastapi import APIRouter, HTTPException

from core import vault_store
from features.browser_pilot import session


def build_router() -> APIRouter:
    router = APIRouter(prefix="/vault", tags=["browser_vault"])

    @router.get("")
    def get_vault(url: str = "") -> dict[str, object]:
        try:
            return {"entries": vault_store.list_entries(url)}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("")
    def post_vault(payload: vault_store.LoginUpsertRequest) -> dict[str, object]:
        try:
            entry, entries = vault_store.upsert_entry(payload)
            return {"entry": entry, "entries": entries}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/{entry_id}")
    def del_vault(entry_id: str, url: str = "") -> dict[str, object]:
        try:
            return {"entries": vault_store.delete_entry(entry_id, url)}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.get("/{entry_id}/reveal")
    def reveal_vault(entry_id: str) -> dict[str, str]:
        try:
            ent = vault_store.get_entry(entry_id)
            return {"id": ent.id, "username": ent.username, "password": ent.password}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/{entry_id}/autofill")
    def autofill_vault(entry_id: str) -> dict[str, object]:
        try:
            ent = vault_store.get_entry(entry_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if not session.is_alive():
            raise HTTPException(status_code=400, detail="Open a webpage in the Built-In Browser first to autofill.")
        session.run_js(vault_store.build_autofill_js(ent.username, ent.password))
        return {"ok": True, "label": ent.label, "username": ent.username}

    return router
