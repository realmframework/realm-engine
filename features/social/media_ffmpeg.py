"""Optional local ffmpeg Quick Reel renderer (9:16 .mp4) & pure-Python .srt Captions generator."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from core import autonomy_rules
from core import social_contracts as sc
from core.db import atomic_write_bytes
from core.subprocess_utils import run_utf8
from features.social import graphics

_FFMPEG_TIMEOUT = 90


def detect_ffmpeg() -> str:
    """Return path to locally installed ffmpeg binary, or empty string if absent (zero bloat)."""
    return shutil.which("ffmpeg") or ""


def _srt_ts(sec: int) -> str:
    h, rem = divmod(max(0, sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},000"


def generate_srt(post: sc.SocialPost, seconds_per_beat: int = 5) -> str:
    """Generate clean standard .srt captions from Reel beats or post paragraphs (works 100% offline)."""
    lines: list[str] = []
    if post.reel_beats:
        for idx, b in enumerate(post.reel_beats, 1):
            start = (idx - 1) * seconds_per_beat
            txt = (b.caption or b.spoken_line or b.visual_cue).strip()
            if txt:
                lines.append(f"{idx}\n{_srt_ts(start)} --> {_srt_ts(start + seconds_per_beat)}\n{txt}\n")
    else:
        paras = [p.strip() for p in post.content.splitlines() if p.strip()][:12]
        for idx, p in enumerate(paras, 1):
            start = (idx - 1) * seconds_per_beat
            lines.append(f"{idx}\n{_srt_ts(start)} --> {_srt_ts(start + seconds_per_beat)}\n{p[:140]}\n")
    return "\n".join(lines)


def _safe_audio_path(root: Path, area: str, rel: str) -> Path | None:
    clean = rel.strip().lstrip("/\\")
    if not clean:
        return None
    base = (root / (area or "knowledge_base")).resolve()
    cand = (base / clean).resolve()
    if not cand.is_relative_to(base) or cand.is_symlink() or not cand.is_file():
        raise ValueError("Audio file must live inside your active workspace and cannot be a symlink.")
    if cand.suffix.lower() not in {".wav", ".mp3", ".m4a", ".aac"}:
        raise ValueError("Supported local audio tracks: .wav, .mp3, .m4a, .aac")
    return cand


def render_slides_reel_mp4(
    root: Path, area: str, post: sc.SocialPost, dest_mp4: Path,
    *, accent_hex: str, glow_hex: str, brand_name: str,
    req: sc.RenderReelRequest,
) -> dict[str, object]:
    """Render a vertical 9:16 (1080x1920) .mp4 Quick Reel via local shell=False ffmpeg (Tier 2)."""
    gate = autonomy_rules.check_action_gate(root, "tier_2", agent_id=req.agent_id, approved=req.approved)
    if gate.get("needs_approval"):
        return {"needs_approval": True, "gate": gate}
    ffmpeg_bin = detect_ffmpeg()
    if not ffmpeg_bin:
        raise RuntimeError("Local ffmpeg was not detected. Install ffmpeg (e.g. 'brew install ffmpeg' or 'winget install Gyan.FFmpeg') to render .mp4 Reels, or export PDF/PNG/SRT right now.")
    if dest_mp4.is_symlink():
        raise ValueError("Reel output path cannot be a symbolic link.")
    audio_path = _safe_audio_path(root, area, req.audio_rel_path)

    # Build 9:16 slide frames via Pillow
    frames_src: list[tuple[str, str]] = (
        [(b.caption or post.title[:60], b.spoken_line or b.visual_cue) for b in post.reel_beats]
        if post.reel_beats
        else [(s.heading, s.body) for s in post.carousel_slides]
    ) or [(post.title[:80], post.content[:260])]

    with tempfile.TemporaryDirectory(prefix="realm_reel_") as td:
        tdir = Path(td)
        list_lines: list[str] = []
        for idx, (hd, bd) in enumerate(frames_src[:12], 1):
            fp = tdir / f"frame_{idx:02d}.png"
            fp.write_bytes(graphics.render_social_graphic_png(hd, bd, brand_name or post.title[:48], preset="reel_9x16", accent_hex=accent_hex, glow_hex=glow_hex, dark_style=True))
            esc_fp = fp.as_posix().replace("'", "'\\''")
            list_lines.append(f"file '{esc_fp}'")
            list_lines.append(f"duration {req.seconds_per_slide}")
        last_fp = (tdir / f"frame_{len(frames_src[:12]):02d}.png").as_posix().replace("'", "'\\''")
        list_lines.append(f"file '{last_fp}'")
        concat_file = tdir / "frames.txt"
        concat_file.write_text("\n".join(list_lines) + "\n", encoding="utf-8")
        out_tmp = tdir / "reel.mp4"
        cmd = [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file)]
        if audio_path is not None:
            cmd += ["-i", str(audio_path), "-shortest"]
        cmd += ["-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-pix_fmt", "yuv420p"]
        if audio_path is not None:
            cmd += ["-c:a", "aac", "-b:a", "128k"]
        cmd.append(str(out_tmp))
        proc = run_utf8(cmd, timeout=_FFMPEG_TIMEOUT, check=False)
        if proc.returncode != 0 or not out_tmp.is_file():
            raise RuntimeError(f"ffmpeg render failed: {(proc.stderr or 'unknown error')[-240:]}")
        atomic_write_bytes(dest_mp4, out_tmp.read_bytes())
    return {"needs_approval": False, "bytes": dest_mp4.stat().st_size, "frames": len(frames_src[:12])}
