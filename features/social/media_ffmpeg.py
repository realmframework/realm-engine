"""Multi-scene local ffmpeg Reels Video Compositor (9:16/1:1/16:9, blur-fit, speed, color & captions)."""

import shutil
import tempfile
from pathlib import Path

from core import autonomy_rules
from core import social_contracts as sc
from core.db import atomic_write_bytes
from core.media_inputs import local_media_options
from core.subprocess_utils import run_utf8
from features.social import media_assets, reel_overlays

_FFMPEG_TIMEOUT = 180
_AAC_ARGS = ["-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k"]
_COLOR_VF = {"cinematic": "eq=contrast=1.12:saturation=0.88:brightness=-0.02", "warm": "eq=saturation=1.18:brightness=0.02,colorbalance=rs=0.06:bs=-0.06", "vivid": "eq=contrast=1.15:saturation=1.35", "bw": "hue=s=0,eq=contrast=1.18"}


def detect_ffmpeg() -> str:
    return shutil.which("ffmpeg") or ""


def _srt_ts(sec_f: float) -> str:
    sec, ms = divmod(int(round(max(0.0, sec_f) * 1000)), 1000)
    h, rem = divmod(sec, 3600)
    return f"{h:02d}:{rem // 60:02d}:{rem % 60:02d},{ms:03d}"


def generate_srt(post: sc.SocialPost, seconds_per_beat: int = 5, scenes: list[sc.ReelSceneSpec] | None = None) -> str:
    """Generate clean standard .srt captions from timeline scenes, Reel beats, or post paragraphs."""
    lines: list[str] = []
    if scenes:
        cur = 0.0
        for idx, s in enumerate(scenes, 1):
            end, txt = cur + max(0.5, float(s.duration)), (s.caption or s.spoken_line).strip()
            if txt:
                lines.append(f"{idx}\n{_srt_ts(cur)} --> {_srt_ts(end)}\n{txt}\n")
            cur = end
        return "\n".join(lines)
    items = [(b.caption or b.spoken_line or b.visual_cue).strip() for b in post.reel_beats] if post.reel_beats else [p.strip()[:140] for p in post.content.splitlines() if p.strip()][:12]
    for idx, txt in enumerate(items, 1):
        if txt:
            start = (idx - 1) * seconds_per_beat
            lines.append(f"{idx}\n{_srt_ts(start)} --> {_srt_ts(start + seconds_per_beat)}\n{txt}\n")
    return "\n".join(lines)


def _safe_audio_path(root: Path, area: str, rel: str) -> Path | None:
    clean = rel.strip().lstrip("/\\")
    if not clean:
        return None
    base = (root / (area or "knowledge_base")).resolve()
    cand = (base / clean).resolve()
    if not cand.is_relative_to(base) or cand.is_symlink() or not cand.is_file():
        raise ValueError("Audio file must live inside your active workspace and cannot be a symlink.")
    if cand.suffix.lower() not in {".wav", ".mp3", ".m4a", ".aac", ".ogg"}:
        raise ValueError("Supported local audio tracks: .wav, .mp3, .m4a, .aac, .ogg")
    return cand


def _resolve_scenes(post: sc.SocialPost | None, req: sc.RenderReelRequest) -> list[sc.ReelSceneSpec]:
    if req.scenes:
        return req.scenes[:24]
    if post and post.reel_beats:
        return [sc.ReelSceneSpec(caption=b.caption or post.title[:60], spoken_line=b.spoken_line or b.visual_cue, duration=float(req.seconds_per_slide)) for b in post.reel_beats[:12]]
    if post and post.carousel_slides:
        return [sc.ReelSceneSpec(caption=s.heading, spoken_line=s.body, duration=float(req.seconds_per_slide)) for s in post.carousel_slides[:12]]
    if post:
        return [sc.ReelSceneSpec(caption=post.title[:80], spoken_line=post.content[:260], duration=float(req.seconds_per_slide))]
    raise ValueError("Add at least one video clip, image, or title card to the timeline before exporting.")


def _scene_filter_graph(w: int, h: int, fps: int, scene: sc.ReelSceneSpec, has_cap: bool, is_video: bool) -> str:
    spd = f",setpts=PTS/{scene.speed:.2f}" if (is_video and abs(scene.speed - 1.0) > 0.02) else ""
    col = f",{_COLOR_VF[scene.color_filter]}" if scene.color_filter in _COLOR_VF else ""
    if scene.fit_mode == "blur_fit":
        base = f"[0:v]split=2[bg0][fg0];[bg0]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},gblur=sigma=24[bg1];[fg0]scale={w}:{h}:force_original_aspect_ratio=decrease[fg1];[bg1][fg1]overlay=(W-w)/2:(H-h)/2,fps={fps}{spd}{col}"
    else:
        base = f"[0:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps={fps}{spd}{col}"
    return f"{base},format=rgba[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]" if has_cap else f"{base},format=yuv420p[v]"


def _render_scene_segment(
    ffmpeg_bin: str, tdir: Path, idx: int, total: int, scene: sc.ReelSceneSpec, media_path: Path | None,
    *, req: sc.RenderReelRequest, accent_hex: str, glow_hex: str, brand_name: str, with_audio: bool,
) -> Path:
    w, h = reel_overlays.ASPECT_DIMS.get(req.aspect_ratio, (1080, 1920))
    seg_out, dur_f, fps = tdir / f"seg_{idx:02d}.mp4", max(0.5, float(scene.duration)), int(req.fps)
    dur, kind = f"{dur_f:.2f}", media_assets.media_kind_for_ext(media_path.suffix) if media_path else "card"
    cap_png: Path | None = None
    if req.burn_captions and scene.caption.strip() and req.caption_style != "none" and kind in {"video", "image"}:
        cap_png = tdir / f"cap_{idx:02d}.png"
        cap_png.write_bytes(reel_overlays.render_caption_overlay_rgba(scene.caption, style=req.caption_style, pos=req.caption_pos, accent_hex=accent_hex, aspect_ratio=req.aspect_ratio))
    if kind == "video" and media_path is not None:
        cmd = [ffmpeg_bin, "-y", "-ss", f"{max(0.0, float(scene.trim_start)):.2f}", "-t", f"{dur_f * max(0.5, float(scene.speed)):.2f}", *local_media_options(media_path), "-i", str(media_path)]
        clip_has_a = with_audio and media_assets.has_audio_stream(media_path)
    else:
        src_img = media_path if (kind == "image" and media_path is not None) else (tdir / f"card_{idx:02d}.png")
        if kind != "image":
            src_img.write_bytes(reel_overlays.render_reel_card_png(scene.caption, scene.spoken_line, brand_name, theme=scene.theme, accent_hex=accent_hex, glow_hex=glow_hex, scene_label=f"{idx:02d}/{total:02d}", aspect_ratio=req.aspect_ratio))
        cmd, clip_has_a = [ffmpeg_bin, "-y", "-loop", "1", "-t", dur, *local_media_options(src_img), "-i", str(src_img)], False
    cmd += ([*local_media_options(cap_png), "-i", str(cap_png)] if cap_png is not None else []) + (["-f", "lavfi", "-t", dur, "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"] if with_audio and not clip_has_a else [])
    cmd += ["-filter_complex", _scene_filter_graph(w, h, fps, scene, cap_png is not None, kind == "video"), "-map", "[v]"]
    if clip_has_a:
        cmd += (["-filter:a", f"atempo={scene.speed:.2f}"] if abs(scene.speed - 1.0) > 0.02 else []) + ["-map", "0:a:0", *_AAC_ARGS]
    elif with_audio:
        cmd += ["-map", f"{2 if cap_png is not None else 1}:a:0", *_AAC_ARGS]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(fps), "-t", dur, str(seg_out)]
    proc = run_utf8(cmd, timeout=_FFMPEG_TIMEOUT, check=False)
    if proc.returncode != 0 or not seg_out.is_file():
        raise RuntimeError(f"ffmpeg scene {idx} failed: {(proc.stderr or 'unknown error')[-240:]}")
    return seg_out


def render_slides_reel_mp4(
    root: Path, area: str, post: sc.SocialPost | None, dest_mp4: Path,
    *, accent_hex: str, glow_hex: str, brand_name: str, req: sc.RenderReelRequest,
) -> dict[str, object]:
    """Render a multi-scene .mp4 Reel via local shell=False ffmpeg (Tier 2)."""
    gate = autonomy_rules.check_action_gate(root, "tier_2", agent_id=req.agent_id, approved=req.approved)
    if gate.get("needs_approval"):
        return {"needs_approval": True, "gate": gate}
    ffmpeg_bin = detect_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("Local ffmpeg was not detected. Install ffmpeg (e.g. 'brew install ffmpeg') to export .mp4 Reels.")
    if dest_mp4.is_symlink():
        raise ValueError("Reel output path cannot be a symbolic link.")
    audio_path = media_assets.resolve_media_file(root, area, req.audio_file) if req.audio_file.strip() else _safe_audio_path(root, area, req.audio_rel_path)
    scenes = _resolve_scenes(post, req)
    with tempfile.TemporaryDirectory(prefix="realm_reel_") as td:
        tdir = Path(td)
        resolved = [media_assets.resolve_media_file(root, area, s.media_file) if s.media_file.strip() else None for s in scenes]
        keep_audio = audio_path is None and not req.mute_clip_audio and any(p is not None and media_assets.media_kind_for_ext(p.suffix) == "video" for p in resolved)
        bname = brand_name or (post.title[:48] if post else req.title[:48])
        segs = [_render_scene_segment(ffmpeg_bin, tdir, i, len(scenes), s, mp, req=req, accent_hex=accent_hex, glow_hex=glow_hex, brand_name=bname, with_audio=keep_audio) for i, (s, mp) in enumerate(zip(scenes, resolved, strict=True), 1)]
        concat_file, out_tmp = tdir / "segments.txt", tdir / "reel.mp4"
        concat_file.write_text("\n".join(f"file '{p.as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for p in segs) + "\n", encoding="utf-8")
        cmd = [ffmpeg_bin, "-y", "-protocol_whitelist", "file", "-f", "concat", "-safe", "0", "-i", str(concat_file)]
        cmd += [*local_media_options(audio_path), "-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0", "-filter:a", f"volume={req.audio_volume:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out_tmp)] if audio_path is not None else ["-c", "copy", "-movflags", "+faststart", str(out_tmp)]
        proc = run_utf8(cmd, timeout=_FFMPEG_TIMEOUT, check=False)
        if proc.returncode != 0 or not out_tmp.is_file():
            raise RuntimeError(f"ffmpeg concat failed: {(proc.stderr or 'unknown error')[-240:]}")
        atomic_write_bytes(dest_mp4, out_tmp.read_bytes())
    return {"needs_approval": False, "bytes": dest_mp4.stat().st_size, "frames": len(scenes), "duration_sec": round(sum(float(s.duration) for s in scenes), 1)}
