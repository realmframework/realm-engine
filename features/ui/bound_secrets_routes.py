"""Local-only FastAPI router for managing destination-bound placeholder secrets."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from core import secret_broker


def build_router() -> APIRouter:
    router = APIRouter(prefix="/api/secrets/bound", tags=["secrets"])

    @router.get("")
    def get_bound_secrets() -> dict[str, object]:
        return {"secrets": secret_broker.list_bound_secrets()}

    @router.post("")
    def save_bound_secret(payload: secret_broker.BoundSecretUpsert) -> dict[str, object]:
        try:
            item = secret_broker.upsert_bound_secret(payload.slug, payload.bound_origin, payload.value, payload.note)
            return {"secret": item, "secrets": secret_broker.list_bound_secrets()}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.delete("/{slug}")
    def remove_bound_secret(slug: str) -> dict[str, object]:
        return {"deleted": secret_broker.delete_bound_secret(slug), "secrets": secret_broker.list_bound_secrets()}

    return router
