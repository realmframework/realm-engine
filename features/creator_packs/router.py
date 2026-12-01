"""Local-only FastAPI router for declarative .realm-pack.zip Blueprint Packs."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, Response, UploadFile

from core import policy
from core.pack_contracts import PackExportRequest
from features.creator_packs import codec, service


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str]) -> APIRouter:
    router = APIRouter(prefix="/api/creator-packs", tags=["creator-packs"], dependencies=[policy.module_access("ai_engineering", get_root)])

    @router.get("/inventory")
    def get_inventory() -> dict[str, object]:
        try:
            return service.get_pack_inventory(get_root(), get_area())
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/export")
    def post_export(payload: PackExportRequest) -> Response:
        try:
            filename, raw = service.export_pack_bytes(get_root(), get_area(), payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return Response(
            content=raw,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    @router.post("/inspect")
    async def post_inspect(file: UploadFile = File(...)) -> dict[str, object]:  # noqa: B008
        raw = await file.read(codec.MAX_ZIP_BYTES + 1)
        try:
            return service.inspect_pack_bytes(raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/import")
    async def post_import(file: UploadFile = File(...)) -> dict[str, object]:  # noqa: B008
        raw = await file.read(codec.MAX_ZIP_BYTES + 1)
        try:
            return service.import_pack_bytes(get_root(), get_area(), raw)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
