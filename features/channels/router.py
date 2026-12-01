"""Local-only FastAPI router for Opt-In Messaging Channels Bridge (Shortcuts/Webhook & Telegram)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from core import channel_contracts as cc
from core import policy
from features.channels import service, telegram


def build_router(get_root: Callable[[], Path], get_area: Callable[[], str], is_local_only: Callable[[], bool]) -> APIRouter:
    router = APIRouter(prefix="/api/channels", tags=["channels"], dependencies=[policy.module_access("channels_bridge", get_root)])

    @router.get("")
    def get_channels(request: Request) -> dict[str, object]:
        try:
            return service.get_overview(get_root(), local_only=is_local_only(), base_url=str(request.base_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.patch("/config")
    def patch_config(payload: cc.ChannelConfigPatch, request: Request) -> dict[str, object]:
        try:
            return service.update_config(get_root(), payload, local_only=is_local_only(), base_url=str(request.base_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/webhook-token/rotate")
    def post_rotate_token(request: Request) -> dict[str, object]:
        try:
            return service.rotate_webhook_token(get_root(), local_only=is_local_only(), base_url=str(request.base_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/telegram/token")
    def post_tg_token(payload: cc.TelegramTokenRequest, request: Request) -> dict[str, object]:
        try:
            return service.save_telegram_token(get_root(), payload.bot_token, local_only=is_local_only(), base_url=str(request.base_url))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/capture")
    def post_local_capture(payload: cc.ChannelCaptureRequest, request: Request) -> dict[str, object]:
        try:
            return service.ingest_message(get_root(), get_area(), payload, local_only=is_local_only(), base_url=str(request.base_url), capture_only=bool(request.scope.get("realm_companion_request")))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/webhook")
    def post_webhook(payload: cc.ChannelCaptureRequest, request: Request, authorization: str = Header(default="")) -> dict[str, object]:
        st = service.load_state(get_root())
        if not st.config.webhook_enabled:
            raise HTTPException(status_code=403, detail="Webhook capture is disabled in Channels Bridge settings.")
        if not telegram.verify_webhook_token(get_root(), authorization):
            raise HTTPException(status_code=401, detail="Invalid or missing Channels Bridge Bearer token.")
        try:
            return service.ingest_message(get_root(), get_area(), payload, local_only=is_local_only(), base_url=str(request.base_url))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/items/{item_id}/approve")
    def post_approve(item_id: str, request: Request) -> dict[str, object]:
        try:
            return service.approve_item(get_root(), get_area(), item_id, local_only=is_local_only(), base_url=str(request.base_url))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/items/{item_id}/dismiss")
    def post_dismiss(item_id: str, request: Request) -> dict[str, object]:
        try:
            return service.dismiss_item(get_root(), item_id, local_only=is_local_only(), base_url=str(request.base_url))
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @router.post("/telegram/poll")
    def post_tg_poll(request: Request) -> dict[str, object]:
        try:
            return service.poll_telegram(get_root(), get_area(), local_only=is_local_only(), base_url=str(request.base_url))
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @router.post("/telegram/reply", response_model=None)
    def post_tg_reply(payload: cc.TelegramReplyRequest) -> dict[str, object] | JSONResponse:
        try:
            res = service.reply_telegram(get_root(), payload, local_only=is_local_only())
            return JSONResponse(status_code=202, content=res) if res.get("needs_approval") else res
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except (ValueError, RuntimeError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return router
