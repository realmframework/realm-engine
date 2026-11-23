"""Per-area persistence & CRUD for Social, Media & Reels Studio (<area>/social_studio.json)."""

from __future__ import annotations

import re
from pathlib import Path

from core import json_store as js
from core import social_contracts as sc

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def store_path(root: Path, area: str) -> Path:
    return js.area_store_path(area or "knowledge_base", "social_studio.json", root)


def load_state(root: Path, area: str) -> sc.SocialStudioState:
    path = store_path(root, area)
    with js.store_lock(path):
        return js.load_model_json(path, sc.SocialStudioState, sc.SocialStudioState)


def save_state(root: Path, area: str, state: sc.SocialStudioState) -> sc.SocialStudioState:
    path = store_path(root, area)
    with js.store_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        return js.save_model_json(state, path, sc.SocialStudioState)


def slugify(raw: str, fallback: str = "social-post") -> str:
    return _SLUG_RE.sub("-", (raw or "").strip().lower()).strip("-")[:56] or fallback


def exports_dir(root: Path, area: str) -> Path:
    safe_area = area or "knowledge_base"
    base = (root / safe_area).resolve()
    if base.is_symlink():
        raise ValueError("Workspace folder cannot be a symbolic link.")
    out = base / "exports" / "social"
    if (base / "exports").is_symlink() or out.is_symlink():
        raise ValueError("Social exports directory cannot be a symbolic link.")
    out.mkdir(parents=True, exist_ok=True)
    return out


def update_brand_voice(root: Path, area: str, voice: sc.BrandVoice) -> sc.SocialStudioState:
    st = load_state(root, area)
    return save_state(root, area, st.model_copy(update={"brand_voice": voice}))


def add_posts(root: Path, area: str, new_posts: list[sc.SocialPost]) -> sc.SocialStudioState:
    st = load_state(root, area)
    merged = [*new_posts, *st.posts][:120]
    return save_state(root, area, st.model_copy(update={"posts": merged}))


def update_post(root: Path, area: str, post_id: str, patch: dict[str, object]) -> tuple[sc.SocialStudioState, sc.SocialPost | None]:
    st = load_state(root, area)
    updated: sc.SocialPost | None = None
    items: list[sc.SocialPost] = []
    for p in st.posts:
        if p.id != post_id:
            items.append(p)
            continue
        merged = {**p.model_dump(), **{k: v for k, v in patch.items() if v is not None}, "updated_at": js.utc_now()}
        updated = sc.SocialPost.model_validate(merged)
        items.append(updated)
    if updated is None:
        return st, None
    return save_state(root, area, st.model_copy(update={"posts": items})), updated


def delete_post(root: Path, area: str, post_id: str) -> tuple[sc.SocialStudioState, bool]:
    st = load_state(root, area)
    kept = [p for p in st.posts if p.id != post_id]
    if len(kept) == len(st.posts):
        return st, False
    return save_state(root, area, st.model_copy(update={"posts": kept})), True


def record_media_job(root: Path, area: str, post_id: str, kind: sc.MediaJobKind, output_path: str, detail: str, *, status: str = "completed") -> tuple[sc.SocialStudioState, sc.MediaJob]:
    st = load_state(root, area)
    job = sc.MediaJob(id=js.new_id("mjob"), post_id=post_id, kind=kind, output_path=output_path[:290], status=status, detail=detail[:290], created_at=js.utc_now())  # type: ignore[arg-type]
    posts = st.posts
    if post_id and output_path and status == "completed":
        posts = [
            p.model_copy(update={"asset_paths": list(dict.fromkeys([output_path, *p.asset_paths]))[:16], "status": "media_ready" if p.status in {"idea", "draft"} else p.status, "updated_at": js.utc_now()})
            if p.id == post_id else p for p in posts
        ]
    saved = save_state(root, area, st.model_copy(update={"posts": posts, "media_jobs": [job, *st.media_jobs][:60]}))
    return saved, job
