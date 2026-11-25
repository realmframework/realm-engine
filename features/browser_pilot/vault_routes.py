"""FastAPI sub-router for the Built-In Browser local Password / Login Vault & origin-verified 1-click Autofill."""

from fastapi import APIRouter, HTTPException

from core import audit_log, runtime, vault_store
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
        live_url, _ = session.refresh_meta()
        root = runtime.data_root()
        try:
            expected_origin = vault_store.require_autofill_origin(ent.origin, live_url)
            script = vault_store.build_autofill_js(ent.username, ent.password, expected_origin)
        except PermissionError as exc:
            live_canon = vault_store.canonical_origin(live_url, allow_bare=False) or "<none>"
            audit_log.record_audit_event(root, "vault_autofill_blocked", actor="browser_vault", detail=f"Blocked autofill for {ent.id}: saved={ent.origin} active={live_canon}")
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        outcome = session.eval_js(script)
        if outcome == "origin_mismatch":
            audit_log.record_audit_event(root, "vault_autofill_blocked", actor="browser_vault", detail=f"Aborted autofill race for {ent.id} on {expected_origin}")
            raise HTTPException(status_code=409, detail="Autofill aborted: page navigated to a different origin during autofill.")
        if outcome not in {"filled", "no_inputs"}:
            raise HTTPException(status_code=409, detail="Autofill could not verify the live browser origin.")
        audit_log.record_audit_event(root, "vault_autofill", actor="browser_vault", detail=f"Autofilled login {ent.id} on {expected_origin} ({outcome})")
        return {"ok": True, "filled": outcome == "filled", "label": ent.label, "username": ent.username, "origin": expected_origin}

    return router
