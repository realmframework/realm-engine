"""Local-only FastAPI router for Opt-In Social, Media & Reels Studio (Bard + Hunter)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, Response

from core import ai_stream, audit_log, autonomy, pdf_fonts, policy
from core import json_store as js
from core import social_contracts as sc
from core.contracts import WorkspaceConfig
from features.social import (
    atomizer,
    graphics,
    media_assets,
    media_ffmpeg,
    media_routes,
    store,
)


def build_router(
    get_root: Callable[[], Path], get_config: Callable[[], WorkspaceConfig],
    stream_messages: ai_stream.StreamMessagesFn | None = None,
    doc_reader: Callable[[str], str] | None = None, push_work_fn: Callable[[str, str, str], int] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/social", tags=["social"])
    def _guard() -> tuple[Path, WorkspaceConfig, str]:
        root, cfg = get_root(), get_config()
        if policy.is_module_policy_disabled("social_studio", root):
            raise HTTPException(status_code=403, detail="Social, Media & Reels Studio is disabled by organization policy.")
        return root, cfg, cfg.knowledge_dir or "knowledge_base"
    def _overview(root: Path, area: str) -> dict[str, object]:
        st = store.load_state(root, area)
        return {"area": area, "brand_voice": st.brand_voice.model_dump(), "posts": [p.model_dump() for p in st.posts], "media_jobs": [j.model_dump() for j in st.media_jobs], "media_assets": media_assets.list_media_assets(root, area), "ffmpeg_available": bool(media_ffmpeg.detect_ffmpeg()), "autonomy": autonomy.get_autonomy_overview(root)}
    def _post(root: Path, area: str, post_id: str) -> tuple[sc.SocialStudioState, sc.SocialPost]:
        st = store.load_state(root, area)
        if (found := next((p for p in st.posts if p.id == post_id), None)) is None:
            raise HTTPException(status_code=404, detail="Social post not found")
        return st, found
    def _save_exp(root: Path, area: str, pid: str, kind: sc.MediaJobKind, fname: str, raw: bytes, summary: str, act: str = "social_export") -> dict[str, object]:
        graphics.write_export_bytes(store.exports_dir(root, area) / fname, raw)
        rel = f"exports/social/{fname}"
        _, job = store.record_media_job(root, area, pid, kind, rel, summary)
        audit_log.record_audit_event(root, act, area=area, detail=f"{kind} -> {rel}")
        return {"path": rel, "url": f"/api/social/exports/{fname}", "job": job.model_dump(), "overview": _overview(root, area)}
    router.include_router(media_routes.build_media_router(_guard, _overview))
    @router.get("")
    def get_overview(request: Request) -> dict[str, object]:
        root, _, area = _guard()
        if request.scope.get("realm_companion_request"):
            posts = store.load_state(root, area).posts[:10]
            return {"posts": [p.model_dump(include={"id", "title", "hook_score", "content"}) for p in posts]}
        return _overview(root, area)
    @router.put("/brand-voice")
    def put_brand_voice(payload: sc.BrandVoice) -> dict[str, object]:
        root, _, area = _guard()
        store.update_brand_voice(root, area, payload)
        return _overview(root, area)
    @router.post("/atomize")
    async def post_atomize(payload: sc.AtomizeRequest) -> dict[str, object]:
        root, cfg, area = _guard()
        src = payload.source_text.strip() or (doc_reader(payload.source_doc_id) if payload.source_doc_id and doc_reader else "")
        if not src:
            raise HTTPException(status_code=400, detail="Provide an idea, draft text, or workspace document to atomize.")
        created = await atomizer.atomize_content(root, area, cfg, payload.model_copy(update={"source_text": src[:8000]}), store.load_state(root, area).brand_voice, stream_messages=stream_messages)
        store.add_posts(root, area, created)
        return {"created": [p.model_dump() for p in created], "overview": _overview(root, area)}
    @router.post("/posts")
    def post_create(payload: sc.SocialPostCreate) -> dict[str, object]:
        root, _, area = _guard()
        score, notes = atomizer.lint_social_post(payload.content, payload.platform, store.load_state(root, area).brand_voice)
        item = sc.SocialPost(id=js.new_id("spost"), hook_score=score, lint_notes=notes, created_at=js.utc_now(), updated_at=js.utc_now(), **payload.model_dump())
        store.add_posts(root, area, [item])
        return {"item": item.model_dump(), "overview": _overview(root, area)}
    @router.patch("/posts/{post_id}")
    def patch_post(post_id: str, payload: sc.SocialPostPatch) -> dict[str, object]:
        root, _, area = _guard()
        st, cur = _post(root, area, post_id)
        data = payload.model_dump(exclude_unset=True)
        data["hook_score"], data["lint_notes"] = atomizer.lint_social_post(str(data.get("content", cur.content)), data.get("platform", cur.platform), st.brand_voice)
        _, item = store.update_post(root, area, post_id, data)
        return {"item": item.model_dump() if item else None, "overview": _overview(root, area)}
    @router.delete("/posts/{post_id}")
    def del_post(post_id: str) -> dict[str, object]:
        root, _, area = _guard()
        if not store.delete_post(root, area, post_id)[1]:
            raise HTTPException(status_code=404, detail="Social post not found")
        return {"ok": True, "overview": _overview(root, area)}

    @router.post("/posts/{post_id}/export-carousel")
    def post_carousel(post_id: str) -> dict[str, object]:
        root, cfg, area = _guard()
        st, post = _post(root, area, post_id)
        raw = graphics.render_carousel_pdf(post, cfg.theme_accent, cfg.theme_glow, pdf_fonts.find_workspace_logo(root), st.brand_voice.brand_name)
        return _save_exp(root, area, post.id, "carousel_pdf", f"{store.slugify(post.title)}-carousel.pdf", raw, f"4:5 PDF Carousel ({len(raw)} bytes)")

    @router.post("/posts/{post_id}/export-graphic")
    def post_graphic(post_id: str, payload: sc.GraphicExportRequest) -> dict[str, object]:
        root, cfg, area = _guard()
        st, post = _post(root, area, post_id)
        slide = post.carousel_slides[payload.slide_index] if payload.slide_index < len(post.carousel_slides) else (post.carousel_slides[0] if post.carousel_slides else None)
        raw = graphics.render_social_graphic_png(slide.heading if slide else post.title, slide.body if slide else post.content[:280], (slide.footer_tag if slide and slide.footer_tag else st.brand_voice.brand_name) or post.platform.upper(), preset=payload.format_preset, accent_hex=cfg.theme_accent, glow_hex=cfg.theme_glow, dark_style=payload.dark_style)
        kind: sc.MediaJobKind = "thumb_png" if payload.format_preset == "thumb_16x9" else "quote_png"
        return _save_exp(root, area, post.id, kind, f"{store.slugify(post.title)}-{payload.format_preset}.png", raw, f"PNG {payload.format_preset} ({len(raw)} bytes)")

    @router.post("/posts/{post_id}/export-srt")
    def post_srt(post_id: str) -> dict[str, object]:
        root, _, area = _guard()
        _, post = _post(root, area, post_id)
        srt = media_ffmpeg.generate_srt(post)
        return {**_save_exp(root, area, post.id, "captions_srt", f"{store.slugify(post.title)}.srt", srt.encode("utf-8"), f"SRT Captions ({len(srt)} chars)"), "srt": srt}

    @router.post("/posts/{post_id}/render-reel")
    def post_reel(post_id: str, payload: sc.RenderReelRequest) -> object:
        root, cfg, area = _guard()
        st, post = _post(root, area, post_id)
        fname = f"{store.slugify(post.title)}-reel.mp4"
        try:
            res = media_ffmpeg.render_slides_reel_mp4(root, area, post, store.exports_dir(root, area) / fname, accent_hex=cfg.theme_accent, glow_hex=cfg.theme_glow, brand_name=st.brand_voice.brand_name, req=payload)
        except (ValueError, RuntimeError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if res.get("needs_approval"):
            return JSONResponse(status_code=202, content=res)
        rel = f"exports/social/{fname}"
        _, job = store.record_media_job(root, area, post.id, "reel_mp4", rel, f"9:16 Reel ({res['frames']} scenes · {res.get('duration_sec', 0)}s)")
        audit_log.record_audit_event(root, "social_media_render", area=area, detail=f"reel_mp4 -> {rel}")
        return {"needs_approval": False, "path": rel, "url": f"/api/social/exports/{fname}", "job": job.model_dump(), "overview": _overview(root, area)}

    @router.get("/posts/{post_id}/export-pack")
    def get_pack(post_id: str) -> Response:
        root, cfg, area = _guard()
        st, post = _post(root, area, post_id)
        pdf_b = graphics.render_carousel_pdf(post, cfg.theme_accent, cfg.theme_glow, pdf_fonts.find_workspace_logo(root), st.brand_voice.brand_name)
        png_b = graphics.render_social_graphic_png(post.title, post.content[:260], st.brand_voice.brand_name or "REALM", accent_hex=cfg.theme_accent, glow_hex=cfg.theme_glow)
        pack = graphics.build_asset_pack_zip(post, media_ffmpeg.generate_srt(post), pdf_b, png_b)
        return Response(pack, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{store.slugify(post.title)}-pack.zip"', "Cache-Control": "no-store"})

    @router.post("/posts/{post_id}/push-work")
    def post_push_work(post_id: str) -> dict[str, object]:
        root, _, area = _guard()
        _, post = _post(root, area, post_id)
        added = push_work_fn(area, f"- Publish [{post.platform}] {post.title}" + (f" (due {post.scheduled_date})" if post.scheduled_date else ""), "") if push_work_fn else 0
        return {"added": added, "overview": _overview(root, area)}

    return router
