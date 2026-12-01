"""Workspace appearance settings and custom logo upload/reset with strict binary validation."""

import time
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from core import desktop_tray, policy
from core.contracts import AppearanceUpdate, WorkspaceConfig
from core.custom_endpoint import normalize_custom_base
from core.db import atomic_write_bytes
from core.output_formats import get_format
from core.runtime import bundle_root
from core.theme_catalog import theme_colors
from features.ui import agent_routes, theme_routes, workspace

MAX_LOGO_BYTES = 2 * 1024 * 1024
LOGO_MEDIA_TYPES: dict[str, str] = {".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp"}
LOGO_STEM = "custom_logo"


def _detect_image_ext(data: bytes) -> str | None:
    """Validate raster image magic bytes only (blocks SVG/HTML script injection)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def _find_custom_logo(root: Path) -> Path | None:
    for ext in LOGO_MEDIA_TYPES:
        candidate = root / f"{LOGO_STEM}{ext}"
        if not candidate.is_symlink() and candidate.is_file():
            return candidate
    return None


def _clear_custom_logos(root: Path) -> None:
    for ext in LOGO_MEDIA_TYPES:
        candidate = root / f"{LOGO_STEM}{ext}"
        if candidate.is_symlink():
            raise HTTPException(status_code=400, detail="Custom logo path cannot be a symbolic link")
        if candidate.is_file():
            candidate.unlink()


def build_router(
    get_config: Callable[[], WorkspaceConfig],
    set_config: Callable[[WorkspaceConfig], None],
) -> APIRouter:
    router = APIRouter()
    default_logo = bundle_root() / "features" / "ui" / "static" / "logo-512.png"

    @router.post("/api/workspace/appearance")
    def save_appearance(update: AppearanceUpdate) -> dict[str, object]:
        patch = update.model_dump(exclude_unset=True)
        if "custom_base_url" in patch:
            try:
                patch["custom_base_url"] = normalize_custom_base(str(patch["custom_base_url"] or ""))
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        with workspace.STATE_LOCK:
            if update.default_answer_format and not get_format(workspace.REPO_ROOT, update.default_answer_format):
                raise HTTPException(status_code=400, detail="Choose an available answer format.")
            current = get_config()
            if update.theme_selection:
                colors = theme_colors(current, update.theme_selection)
                if colors is None:
                    raise HTTPException(status_code=400, detail="Choose an available theme.")
                patch.update(theme_accent=colors[0], theme_glow=colors[1])
            elif {"theme_accent", "theme_glow"} & patch.keys():
                patch["theme_selection"] = ""
            updated = policy.apply_policy_to_workspace(current.model_copy(update=patch), workspace.REPO_ROOT)
            workspace.save_workspace_config(updated)
            set_config(updated)
        autostart: dict[str, object] | None = None
        if "launch_at_login" in patch:
            autostart = desktop_tray.sync_launch_at_login(bool(updated.launch_at_login), data_dir=workspace.REPO_ROOT)
        payload: dict[str, object] = {"config": updated.model_dump(), "policy": policy.public_policy_summary(workspace.REPO_ROOT)}
        if autostart is not None:
            payload["autostart"] = autostart
        return payload

    @router.post("/api/workspace/reset-defaults")
    def reset_all_defaults() -> dict[str, object]:
        """Restore REALM default settings & logo without touching user vaults, guides, or chats."""
        with workspace.STATE_LOCK:
            current = get_config()
            _clear_custom_logos(workspace.REPO_ROOT)
            restored = policy.apply_policy_to_workspace(
                WorkspaceConfig(knowledge_dir=current.knowledge_dir, active_dirs=list(current.active_dirs), custom_themes=current.custom_themes),
                workspace.REPO_ROOT,
            )
            workspace.save_workspace_config(restored)
            set_config(restored)
        desktop_tray.sync_launch_at_login(False, data_dir=workspace.REPO_ROOT)
        return {"config": restored.model_dump(), "logo_url": "/static/logo-512.png"}

    @router.get("/api/workspace/logo")
    def get_logo() -> FileResponse:
        with workspace.STATE_LOCK:
            custom = _find_custom_logo(workspace.REPO_ROOT)
        target = custom or default_logo
        media_type = LOGO_MEDIA_TYPES.get(target.suffix.lower(), "image/png")
        return FileResponse(target, media_type=media_type, headers={"Cache-Control": "no-store"})

    @router.get("/api/workspace/logo/status")
    def logo_status() -> dict[str, object]:
        with workspace.STATE_LOCK:
            custom = _find_custom_logo(workspace.REPO_ROOT)
        version = int(custom.stat().st_mtime) if custom else 0
        return {"custom": custom is not None, "url": f"/api/workspace/logo?v={version}" if custom else "/static/logo-512.png"}

    @router.post("/api/workspace/logo")
    async def upload_logo(file: Annotated[UploadFile, File(...)]) -> dict[str, object]:
        raw = await file.read(MAX_LOGO_BYTES + 1)
        if not raw:
            raise HTTPException(status_code=400, detail="Logo file is empty")
        if len(raw) > MAX_LOGO_BYTES:
            raise HTTPException(status_code=413, detail="Logo image must be 2 MB or smaller")
        ext = _detect_image_ext(raw)
        if not ext:
            raise HTTPException(status_code=400, detail="Unsupported image format. Please upload a PNG, JPG, or WebP image.")
        with workspace.STATE_LOCK:
            workspace.REPO_ROOT.mkdir(parents=True, exist_ok=True)
            target = workspace.REPO_ROOT / f"{LOGO_STEM}{ext}"
            if target.is_symlink():
                raise HTTPException(status_code=400, detail="Custom logo path cannot be a symbolic link")
            atomic_write_bytes(target, raw)
            for other_ext in LOGO_MEDIA_TYPES:
                if other_ext != ext:
                    other = workspace.REPO_ROOT / f"{LOGO_STEM}{other_ext}"
                    if other.is_file() and not other.is_symlink():
                        other.unlink(missing_ok=True)
        return {"custom": True, "url": f"/api/workspace/logo?v={int(time.time() * 1000)}"}

    @router.delete("/api/workspace/logo")
    def reset_logo() -> dict[str, object]:
        with workspace.STATE_LOCK:
            _clear_custom_logos(workspace.REPO_ROOT)
        return {"custom": False, "url": "/static/logo-512.png"}
    router.include_router(agent_routes.build_router(get_config, set_config))
    router.include_router(theme_routes.build_router(get_config, set_config))
    return router
