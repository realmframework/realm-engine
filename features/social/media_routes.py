"""Media Bin upload/streaming, rendered export preview & local TTS voiceover routes for Social Studio."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse

from core import audit_log
from core import social_contracts as sc
from core.contracts import WorkspaceConfig
from features.social import media_assets


def build_media_router(
    guard: Callable[[], tuple[Path, WorkspaceConfig, str]],
    overview_fn: Callable[[Path, str], dict[str, object]],
) -> APIRouter:
    router = APIRouter()

    @router.post("/media/upload")
    async def post_media_upload(file: UploadFile) -> dict[str, object]:
        root, _, area = guard()
        data = await file.read()
        try:
            asset = media_assets.save_media_upload(root, area, file.filename or "clip.mp4", data)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        audit_log.record_audit_event(root, "social_media_upload", area=area, detail=f"{asset['kind']}:{asset['name']}")
        return {"asset": asset, "overview": overview_fn(root, area)}

    @router.get("/media/{filename}")
    def get_media_file(filename: str) -> FileResponse:
        root, _, area = guard()
        try:
            path = media_assets.resolve_media_file(root, area, filename)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return FileResponse(path, media_type=media_assets.MIME_MAP.get(path.suffix.lower(), "application/octet-stream"))

    @router.delete("/media/{filename}")
    def delete_media_file(filename: str) -> dict[str, object]:
        root, _, area = guard()
        try:
            ok = media_assets.delete_media_asset(root, area, filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if not ok:
            raise HTTPException(status_code=404, detail="Media asset not found.")
        return {"deleted": True, "overview": overview_fn(root, area)}

    @router.post("/media/voiceover")
    def post_voiceover(payload: sc.VoiceoverRequest) -> dict[str, object]:
        root, cfg, area = guard()
        try:
            asset = media_assets.synthesize_voiceover_asset(root, area, payload.text, payload.language or cfg.language, payload.title)
        except RuntimeError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"asset": asset, "overview": overview_fn(root, area)}

    @router.get("/exports/{filename}")
    def get_export_file(filename: str) -> FileResponse:
        root, _, area = guard()
        try:
            path = media_assets.resolve_export_file(root, area, filename)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return FileResponse(path, media_type=media_assets.MIME_MAP.get(path.suffix.lower(), "application/octet-stream"))

    return router
