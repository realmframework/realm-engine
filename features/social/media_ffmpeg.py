"""Multi-scene local ffmpeg 9:16 Reels Video Compositor & pure-Python .srt Captions generator."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from core import autonomy_rules
from core import social_contracts as sc
from core.db import atomic_write_bytes
from core.subprocess_utils import run_utf8
from features.social import media_assets, reel_overlays

_FFMPEG_TIMEOUT = 150
_AAC_ARGS = ["-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k"]


def detect_ffmpeg() -> str:
    return shutil.which("ffmpeg") or ""
def _srt_ts(sec_f: float) -> str:
    sec, ms = divmod(int(round(max(0.0, sec_f) * 1000)), 1000)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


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


def _resolve_scenes(post: sc.SocialPost, req: sc.RenderReelRequest) -> list[sc.ReelSceneSpec]:
    if req.scenes:
        return req.scenes[:24]
    if post.reel_beats:
        return [sc.ReelSceneSpec(caption=b.caption or post.title[:60], spoken_line=b.spoken_line or b.visual_cue, duration=float(req.seconds_per_slide)) for b in post.reel_beats[:12]]
    if post.carousel_slides:
        return [sc.ReelSceneSpec(caption=s.heading, spoken_line=s.body, duration=float(req.seconds_per_slide)) for s in post.carousel_slides[:12]]
    return [sc.ReelSceneSpec(caption=post.title[:80], spoken_line=post.content[:260], duration=float(req.seconds_per_slide))]


def _render_scene_segment(
    ffmpeg_bin: str, tdir: Path, idx: int, total: int, scene: sc.ReelSceneSpec,
    media_path: Path | None, *, req: sc.RenderReelRequest, accent_hex: str, glow_hex: str, brand_name: str, with_audio: bool,
) -> Path:
    seg_out, dur, fps = tdir / f"seg_{idx:02d}.mp4", f"{max(0.5, float(scene.duration)):.2f}", int(req.fps)
    kind = media_assets.media_kind_for_ext(media_path.suffix) if media_path else "card"
    cap_png: Path | None = None
    if req.burn_captions and scene.caption.strip() and req.caption_style != "none" and kind in {"video", "image"}:
        cap_png = tdir / f"cap_{idx:02d}.png"
        cap_png.write_bytes(reel_overlays.render_caption_overlay_rgba(scene.caption, style=req.caption_style, pos=req.caption_pos, accent_hex=accent_hex))

    if kind == "video" and media_path is not None:
        cmd = [ffmpeg_bin, "-y", "-ss", f"{max(0.0, float(scene.trim_start)):.2f}", "-t", dur, "-i", str(media_path)]
        clip_has_a = with_audio and media_assets.has_audio_stream(media_path)
    else:
        src_img = media_path if (kind == "image" and media_path is not None) else (tdir / f"card_{idx:02d}.png")
        if kind != "image":
            src_img.write_bytes(reel_overlays.render_reel_card_png(scene.caption or brand_name, scene.spoken_line, brand_name, theme=scene.theme, accent_hex=accent_hex, glow_hex=glow_hex, scene_label=f"{idx:02d}/{total:02d}"))
        cmd, clip_has_a = [ffmpeg_bin, "-y", "-loop", "1", "-t", dur, "-i", str(src_img)], False

    vf = f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={fps}"
    if cap_png is not None:
        cmd += ["-i", str(cap_png)]
    if with_audio and not clip_has_a:
        cmd += ["-f", "lavfi", "-t", dur, "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
    if cap_png is not None:
        cmd += ["-filter_complex", f"{vf},format=rgba[bg];[bg][1:v]overlay=0:0,format=yuv420p[v]", "-map", "[v]"]
    else:
        cmd += ["-vf", f"{vf},format=yuv420p", "-map", "0:v:0"]
    if clip_has_a:
        cmd += ["-map", "0:a:0", *_AAC_ARGS]
    elif with_audio:
        cmd += ["-map", f"{2 if cap_png is not None else 1}:a:0", *_AAC_ARGS]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p", "-r", str(fps), "-shortest", str(seg_out)]
    proc = run_utf8(cmd, timeout=_FFMPEG_TIMEOUT, check=False)
    if proc.returncode != 0 or not seg_out.is_file():
        raise RuntimeError(f"ffmpeg scene {idx} failed: {(proc.stderr or 'unknown error')[-240:]}")
    return seg_out


def render_slides_reel_mp4(
    root: Path, area: str, post: sc.SocialPost, dest_mp4: Path,
    *, accent_hex: str, glow_hex: str, brand_name: str, req: sc.RenderReelRequest,
) -> dict[str, object]:
    """Render a vertical 9:16 (1080x1920) multi-scene .mp4 Reel via local shell=False ffmpeg (Tier 2)."""
    gate = autonomy_rules.check_action_gate(root, "tier_2", agent_id=req.agent_id, approved=req.approved)
    if gate.get("needs_approval"):
        return {"needs_approval": True, "gate": gate}
    ffmpeg_bin = detect_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("Local ffmpeg was not detected. Install ffmpeg (e.g. 'brew install ffmpeg' or 'winget install Gyan.FFmpeg') to render .mp4 Reels.")
    if dest_mp4.is_symlink():
        raise ValueError("Reel output path cannot be a symbolic link.")
    audio_path = media_assets.resolve_media_file(root, area, req.audio_file) if req.audio_file.strip() else _safe_audio_path(root, area, req.audio_rel_path)
    scenes = _resolve_scenes(post, req)

    with tempfile.TemporaryDirectory(prefix="realm_reel_") as td:
        tdir = Path(td)
        resolved = [media_assets.resolve_media_file(root, area, s.media_file) if s.media_file.strip() else None for s in scenes]
        keep_clip_audio = audio_path is None and not req.mute_clip_audio and any(p is not None and media_assets.media_kind_for_ext(p.suffix) == "video" for p in resolved)
        seg_paths = [
            _render_scene_segment(ffmpeg_bin, tdir, idx, len(scenes), sc_item, mp, req=req, accent_hex=accent_hex, glow_hex=glow_hex, brand_name=brand_name or post.title[:48], with_audio=keep_clip_audio)
            for idx, (sc_item, mp) in enumerate(zip(scenes, resolved, strict=True), 1)
        ]
        concat_file = tdir / "segments.txt"
        concat_file.write_text("\n".join(f"file '{p.as_posix().replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}'" for p in seg_paths) + "\n", encoding="utf-8")
        out_tmp = tdir / "reel.mp4"
        cmd = [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file)]
        if audio_path is not None:
            cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0", "-filter:a", f"volume={req.audio_volume:.2f}", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out_tmp)]
        else:
            cmd += ["-c", "copy", "-movflags", "+faststart", str(out_tmp)]
        proc = run_utf8(cmd, timeout=_FFMPEG_TIMEOUT, check=False)
        if proc.returncode != 0 or not out_tmp.is_file():
            raise RuntimeError(f"ffmpeg concat failed: {(proc.stderr or 'unknown error')[-240:]}")
        atomic_write_bytes(dest_mp4, out_tmp.read_bytes())
    return {"needs_approval": False, "bytes": dest_mp4.stat().st_size, "frames": len(scenes), "duration_sec": round(sum(float(s.duration) for s in scenes), 1)}
