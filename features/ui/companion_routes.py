"""Local-only routes for Opt-In Private LAN / Tailscale Mobile Companion PWA."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import Field

from core import audit_log, companion, contracts
from features.ui import companion_template, workspace


class CompanionPairBody(contracts.StrictModel):
    token: str = Field(..., min_length=8, max_length=128)


def _is_loopback_peer(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in {"127.0.0.1", "::1", "localhost", "testclient"}


def build_router(get_config: Callable[[], contracts.WorkspaceConfig]) -> APIRouter:
    router = APIRouter(tags=["companion"])
    _ = get_config

    @router.get("/companion", response_class=HTMLResponse)
    def companion_page() -> HTMLResponse:
        return HTMLResponse(content=companion_template.COMPANION_HTML)

    @router.get("/companion/manifest.webmanifest")
    def companion_manifest() -> JSONResponse:
        return JSONResponse(
            content={
                "name": "REALM Companion",
                "short_name": "REALM",
                "start_url": "/companion",
                "display": "standalone",
                "background_color": "#04060F",
                "theme_color": "#04060F",
                "icons": [
                    {"src": "/static/logo-192.png", "sizes": "192x192", "type": "image/png"},
                    {"src": "/static/logo-512.png", "sizes": "512x512", "type": "image/png"},
                ],
            },
            media_type="application/manifest+json",
        )

    @router.get("/api/companion/status")
    def companion_status(request: Request) -> dict[str, object]:
        if not _is_loopback_peer(request):
            raise HTTPException(status_code=403, detail="Companion pairing status is only visible on the host desktop.")
        port = request.url.port or 8000
        return companion.build_companion_status(workspace.REPO_ROOT, port=port)

    @router.post("/api/companion/rotate")
    def companion_rotate(request: Request) -> dict[str, object]:
        if not _is_loopback_peer(request):
            raise HTTPException(status_code=403, detail="Only the host desktop can rotate Companion tokens.")
        companion.rotate_secrets(workspace.REPO_ROOT)
        audit_log.record_audit_event(workspace.REPO_ROOT, "companion_rotate", detail="Rotated Mobile Companion pairing token & revoked sessions")
        return companion.build_companion_status(workspace.REPO_ROOT, port=request.url.port or 8000)

    @router.post("/api/companion/pair")
    def companion_pair(payload: CompanionPairBody) -> JSONResponse:
        root = workspace.REPO_ROOT
        if not companion.verify_pairing_token(root, payload.token):
            raise HTTPException(status_code=401, detail="Invalid Companion pairing token.")
        val = companion.sign_session_cookie(root)
        resp = JSONResponse(content={"paired": True})
        resp.set_cookie(companion.COOKIE_NAME, val, httponly=True, samesite="strict", path="/", max_age=60 * 60 * 24 * 14)
        audit_log.record_audit_event(root, "companion_pair", detail="Paired Mobile Companion device")
        return resp

    @router.post("/api/companion/logout")
    def companion_logout() -> JSONResponse:
        resp = JSONResponse(content={"ok": True})
        resp.delete_cookie(companion.COOKIE_NAME, path="/")
        return resp

    return router
