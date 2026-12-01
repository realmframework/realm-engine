"""Multi-Platform Content Atomizer (Bard + Person Card) & deterministic Hunter Hook/Cliché Linter."""

from __future__ import annotations

import json
import re
from pathlib import Path

from core import agent_personas, ai_stream
from core import json_store as js
from core import social_contracts as sc
from core.contracts import WorkspaceConfig

_JSON_RE = re.compile(r"\{[\s\S]*\}")
_SENT_RE = re.compile(r"(?<=[.!?])\s+|\n+")


def lint_social_post(content: str, platform: sc.SocialPlatform, voice: sc.BrandVoice) -> tuple[int, list[str]]:
    """Deterministic zero-token Hunter Hook, Length & Cliché Linter (scores 0–100)."""
    text = (content or "").strip()
    if not text:
        return 0, ["Post body is empty — add an opening hook and 2–3 concrete points."]
    score, notes = 55, []
    first_line = text.splitlines()[0].strip()
    if 18 <= len(first_line) <= 135:
        score += 15
    else:
        notes.append("Tighten the opening hook to 18–135 chars so it stays crisp above the fold.")
    if any(ch in first_line for ch in ("?", ":", "—", "1", "2", "3", "4", "5", "%")):
        score += 10
    else:
        notes.append("Consider opening with a sharp question, number, or specific contrast.")
    if "\n" in text:
        score += 10
    else:
        notes.append("Add line breaks or short bullets for mobile scannability.")
    if "?" in text[-220:] or any(w in text[-220:].lower() for w in ("reply", "comment", "share", "try", "link", "download", "save")):
        score += 10
    else:
        notes.append("Add a clear closing Call-To-Action or question.")
    low = text.lower()
    hits = [c for c in voice.banned_cliches if c.strip() and c.strip().lower() in low]
    if hits:
        score -= min(30, 12 * len(hits))
        notes.append("Replace AI cliché(s): " + ", ".join(hits[:4]))
    if platform == "x_thread":
        long_parts = [i + 1 for i, p in enumerate(text.split("\n\n")) if len(p.strip()) > 280]
        if long_parts:
            score -= 10
            notes.append(f"X/Thread post(s) {', '.join(map(str, long_parts[:3]))} exceed 280 chars.")
    elif platform == "linkedin" and len(text) > 2800:
        score -= 10
        notes.append("LinkedIn post exceeds 2,800 chars — tighten for better retention.")
    return max(0, min(100, score)), notes[:8]


def _extract_points(raw: str) -> list[str]:
    clean = re.sub(r"^#+\s*", "", raw.strip(), flags=re.MULTILINE)
    chunks = [c.strip(" -*•\t") for c in _SENT_RE.split(clean) if len(c.strip(" -*•\t")) >= 16]
    return chunks[:6] or [clean[:240] or "Key insight worth sharing."]


def _offline_post(platform: sc.SocialPlatform, title: str, raw: str, voice: sc.BrandVoice, doc_id: str) -> sc.SocialPost:
    pts = _extract_points(raw)
    cta = voice.default_cta or "What is your take?"
    tags = [h if h.startswith("#") else f"#{h}" for h in voice.signature_hashtags[:5] if h.strip()]
    slides, beats = [], []
    if platform == "linkedin":
        bullets = "\n".join(f"• {p[:180]}" for p in pts[:4])
        body = f"{title}: 3 lessons worth keeping.\n\n{bullets}\n\n{cta}" + (f"\n\n{' '.join(tags)}" if tags else "")
        slides = [sc.CarouselSlide(heading=title[:90], body=pts[0][:240], footer_tag=voice.brand_name[:40] or "Slide 1")] + [
            sc.CarouselSlide(heading=f"Point {i}", body=p[:260], footer_tag=f"{i + 1}/{min(len(pts), 4) + 2}") for i, p in enumerate(pts[:4], 1)
        ] + [sc.CarouselSlide(heading="Next Step", body=cta[:240], footer_tag=voice.brand_name[:40] or "Save & Share")]
    elif platform == "x_thread":
        parts = [f"1/ {title} — quick thread on what actually works:"] + [f"{i + 2}/ {p[:245]}" for i, p in enumerate(pts[:4])] + [f"{min(len(pts), 4) + 2}/ {cta[:240]}"]
        body = "\n\n".join(parts)
    elif platform in {"instagram_reel", "youtube_short"}:
        beats = [
            sc.ReelBeat(timecode="00:00–00:04", visual_cue="Direct eye-contact hook + bold title card", spoken_line=f"Stop scrolling — here is the truth about {title}.", caption=title[:90]),
            *[sc.ReelBeat(timecode=f"00:{4 + i * 8:02d}–00:{12 + i * 8:02d}", visual_cue=f"B-roll / screen demo for point {i + 1}", spoken_line=p[:220], caption=p[:95]) for i, p in enumerate(pts[:3])],
            sc.ReelBeat(timecode="00:28–00:35", visual_cue="Closing card + CTA overlay", spoken_line=cta[:200], caption=cta[:90]),
        ]
        body = "\n".join(f"[{b.timecode}] {b.spoken_line} (Visual: {b.visual_cue})" for b in beats)
    else:
        body = f"Subject: {title}\n\n" + "\n\n".join(pts[:4]) + f"\n\n{cta}"
    score, notes = lint_social_post(body, platform, voice)
    now = js.utc_now()
    return sc.SocialPost(id=js.new_id("spost"), title=f"{title[:95]} ({platform.replace('_', ' ').title()})", platform=platform, status="draft", content=body[:5800], hook_score=score, lint_notes=notes, hashtags=tags, carousel_slides=slides, reel_beats=beats, source_doc_id=doc_id, created_at=now, updated_at=now)


async def atomize_content(
    root: Path, area: str, cfg: WorkspaceConfig, req: sc.AtomizeRequest,
    voice: sc.BrandVoice, *, stream_messages: ai_stream.StreamMessagesFn | None = None,
) -> list[sc.SocialPost]:
    """Generate platform-native social posts (AI-enhanced with deterministic offline fallback)."""
    raw = req.source_text.strip()
    title = req.title.strip() or (raw.splitlines()[0].strip("# ").strip()[:80] if raw else "Untitled Idea")
    base_plats: list[sc.SocialPlatform] = req.platforms or ["linkedin", "x_thread", "instagram_reel"]
    platforms: list[sc.SocialPlatform] = list(dict.fromkeys(base_plats))
    drafts = [_offline_post(pl, title, raw, voice, req.source_doc_id) for pl in platforms]
    if not req.use_ai or stream_messages is None or not raw:
        return drafts
    try:
        prov, model = ai_stream.resolve_background_provider(cfg)
    except PermissionError:
        return drafts
    if not ai_stream.is_local_policy_satisfied(cfg, prov, model):
        return drafts
    is_local = ai_stream.is_local_model_call(cfg, prov, model)
    _, persona = agent_personas.active_persona_prompt(root, req.agent_id or "mikael", cfg.agent_name, area=area, query=title, is_local_model=is_local)
    sys_msg = (
        f"{persona}\n\nBrand Voice: tone='{voice.tone}', audience='{voice.audience}', CTA='{voice.default_cta}', avoid clichés={voice.banned_cliches}.\n"
        'Return ONLY JSON mapping platform key -> {"content":"...","hashtags":["#tag"]}. Platforms: ' + ", ".join(platforms)
    )
    try:
        tcfg = ai_stream.build_workspace_tutor_config(cfg, prov, model, temperature=0.4)
        out = await ai_stream.collect_stream_text(stream_messages, [{"role": "system", "content": sys_msg}, {"role": "user", "content": f"Title: {title}\n\nSource:\n{raw[:3600]}"}], tcfg, max_tokens=1600)
        m = _JSON_RE.search(re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", out, flags=re.IGNORECASE))
        parsed = json.loads(m.group(0)) if m else {}
    except Exception:
        return drafts
    if not isinstance(parsed, dict):
        return drafts
    upgraded: list[sc.SocialPost] = []
    for d in drafts:
        ai_item = parsed.get(d.platform)
        if isinstance(ai_item, dict) and isinstance(ai_item.get("content"), str) and ai_item["content"].strip():
            txt = ai_item["content"].strip()[:5800]
            score, notes = lint_social_post(txt, d.platform, voice)
            tags = [str(x) for x in (ai_item.get("hashtags") or d.hashtags)][:12] if isinstance(ai_item.get("hashtags"), list) else d.hashtags
            upgraded.append(d.model_copy(update={"content": txt, "hook_score": score, "lint_notes": notes, "hashtags": tags}))
        else:
            upgraded.append(d)
    return upgraded


def atomize_sync(root: Path, area: str, title: str, body: str, platforms_csv: str = "linkedin,x_thread") -> str:
    """Synchronous offline atomizer bridge for scheduled workflows (zero network/LLM dependency)."""
    from features.social import store

    valid: dict[str, sc.SocialPlatform] = {"linkedin": "linkedin", "x_thread": "x_thread", "instagram_reel": "instagram_reel", "youtube_short": "youtube_short", "newsletter": "newsletter"}
    plats: list[sc.SocialPlatform] = [valid[p.strip().lower()] for p in platforms_csv.split(",") if p.strip().lower() in valid] or ["linkedin", "x_thread"]
    voice = store.load_state(root, area).brand_voice
    drafts = [_offline_post(pl, title or "Workflow Post", body or title, voice, "") for pl in dict.fromkeys(plats)]
    store.add_posts(root, area, drafts)
    return "\n".join(f"- [{d.platform}] {d.title} (Hook {d.hook_score}/100)" for d in drafts)
