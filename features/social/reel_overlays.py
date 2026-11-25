"""High-craft 1080x1920 Pillow Reel visual cards & transparent RGBA caption overlays (zero drawtext)."""

from __future__ import annotations

import io
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.pdf_fonts import hex_to_rgb

_REEL_THEMES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "obsidian": ((7, 11, 24), (16, 28, 52), (238, 242, 248), (165, 185, 212)),
    "sunset": ((22, 10, 28), (58, 22, 44), (255, 244, 240), (242, 186, 174)),
    "emerald": ((6, 20, 18), (12, 46, 39), (236, 253, 245), (153, 216, 198)),
    "studio_light": ((244, 247, 252), (226, 234, 246), (15, 23, 42), (71, 85, 105)),
}


def _load_font(size: int, *, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
    )
    for p in candidates:
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _vertical_gradient(w: int, h: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    base = Image.new("RGB", (1, h))
    px = base.load()
    if px is not None:
        for y in range(h):
            t = y / max(1, h - 1)
            px[0, y] = (
                int(top[0] + (bottom[0] - top[0]) * t),
                int(top[1] + (bottom[1] - top[1]) * t),
                int(top[2] + (bottom[2] - top[2]) * t),
            )
    return base.resize((w, h), Image.Resampling.BILINEAR)


def render_reel_card_png(
    heading: str, body: str, brand: str, *, theme: str = "obsidian",
    accent_hex: str = "#4BB8E8", glow_hex: str = "#6366F1", scene_label: str = "",
) -> bytes:
    """Render a sleek 1080x1920 vertical gradient scene card for Reels."""
    w, h = 1080, 1920
    top, bot, fg, muted = _REEL_THEMES.get(theme, _REEL_THEMES["obsidian"])
    acc, glow = hex_to_rgb(accent_hex, "#4BB8E8"), hex_to_rgb(glow_hex, "#6366F1")
    img = _vertical_gradient(w, h, top, bot)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, 16], fill=acc)
    draw.rectangle([0, h - 14, w, h], fill=glow)
    pad = 92
    draw.rounded_rectangle([pad - 28, 300, w - pad + 28, 1520], radius=44, outline=acc, width=3)
    b_font = _load_font(34, bold=True)
    h_font = _load_font(68, bold=True)
    t_font = _load_font(42, bold=False)
    if brand.strip() or scene_label:
        draw.text((pad, 355), (brand.strip() or "REALM STUDIO").upper()[:36], fill=acc, font=b_font)
    if scene_label:
        draw.text((w - pad - 140, 355), scene_label, fill=muted, font=b_font)
    y = 485
    for ln in textwrap.wrap((heading or "REALM Reel").strip(), width=21)[:5]:
        draw.text((pad, y), ln, fill=fg, font=h_font)
        y += 88
    if body.strip():
        y += 40
        for ln in textwrap.wrap(body.strip()[:340], width=31)[:7]:
            draw.text((pad, y), ln, fill=muted, font=t_font)
            y += 58
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render_caption_overlay_rgba(
    caption: str, *, style: str = "glass_pill", pos: str = "bottom", accent_hex: str = "#4BB8E8",
) -> bytes:
    """Render a transparent 1080x1920 RGBA caption overlay PNG for universal ffmpeg compositing."""
    w, h = 1080, 1920
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    text = (caption or "").strip()
    if not text or style == "none":
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    draw = ImageDraw.Draw(img)
    acc = hex_to_rgb(accent_hex, "#4BB8E8")
    font_size = 56 if style == "bold_pop" else 48
    font = _load_font(font_size, bold=True)
    lines = textwrap.wrap(text[:220], width=22 if style == "bold_pop" else 26)[:4]
    line_h = int(font_size * 1.32)
    block_h = len(lines) * line_h
    y0 = 330 if pos == "top" else (int((h - block_h) * 0.48) if pos == "center" else h - block_h - 330)
    if style == "glass_pill":
        draw.rounded_rectangle([72, y0 - 34, w - 72, y0 + block_h + 30], radius=34, fill=(8, 13, 26, 205), outline=(*acc, 210), width=4)
    elif style == "subtitle_bar":
        draw.rectangle([0, y0 - 32, w, y0 + block_h + 32], fill=(4, 6, 15, 215))
        draw.rectangle([0, y0 - 32, w, y0 - 26], fill=(*acc, 255))
    for i, ln in enumerate(lines):
        bbox = draw.textbbox((0, 0), ln, font=font)
        tw = bbox[2] - bbox[0]
        x = max(84, (w - tw) // 2)
        y = y0 + i * line_h
        if style == "bold_pop":
            draw.text((x, y), ln, fill=(255, 255, 255, 255), font=font, stroke_width=6, stroke_fill=(6, 10, 20, 245))
        else:
            draw.text((x, y), ln, fill=(244, 247, 252, 255), font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
