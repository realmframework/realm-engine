"""High-craft Pillow Reel visual cards & transparent RGBA caption overlays (9:16, 1:1, 16:9)."""

from __future__ import annotations

import io
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from core.pdf_fonts import hex_to_rgb

ASPECT_DIMS: dict[str, tuple[int, int]] = {"9:16": (1080, 1920), "1:1": (1080, 1080), "16:9": (1920, 1080)}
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
            px[0, y] = (int(top[0] + (bottom[0] - top[0]) * t), int(top[1] + (bottom[1] - top[1]) * t), int(top[2] + (bottom[2] - top[2]) * t))
    return base.resize((w, h), Image.Resampling.BILINEAR)


def render_reel_card_png(
    heading: str, body: str, brand: str, *, theme: str = "obsidian",
    accent_hex: str = "#4BB8E8", glow_hex: str = "#6366F1", scene_label: str = "", aspect_ratio: str = "9:16",
) -> bytes:
    """Render a sleek vertical/square/landscape gradient title card."""
    w, h = ASPECT_DIMS.get(aspect_ratio, (1080, 1920))
    top, bot, fg, muted = _REEL_THEMES.get(theme, _REEL_THEMES["obsidian"])
    acc, glow = hex_to_rgb(accent_hex, "#4BB8E8"), hex_to_rgb(glow_hex, "#6366F1")
    img = _vertical_gradient(w, h, top, bot)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, 14], fill=acc)
    draw.rectangle([0, h - 12, w, h], fill=glow)
    pad, box_top, box_bot = int(w * 0.085), int(h * 0.16), int(h * 0.84)
    draw.rounded_rectangle([pad - 24, box_top, w - pad + 24, box_bot], radius=36, outline=acc, width=3)
    b_font, h_font, t_font = _load_font(32, bold=True), _load_font(64, bold=True), _load_font(40, bold=False)
    if brand.strip():
        draw.text((pad, box_top + 46), brand.strip().upper()[:36], fill=acc, font=b_font)
    if scene_label:
        draw.text((w - pad - 130, box_top + 46), scene_label, fill=muted, font=b_font)
    y = box_top + int((box_bot - box_top) * 0.22)
    wrap_w = 22 if w <= 1080 else 36
    for ln in textwrap.wrap((heading or "").strip(), width=wrap_w)[:4]:
        draw.text((pad, y), ln, fill=fg, font=h_font)
        y += 80
    if body.strip():
        y += 28
        for ln in textwrap.wrap(body.strip()[:340], width=wrap_w + 10)[:6]:
            draw.text((pad, y), ln, fill=muted, font=t_font)
            y += 54
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render_caption_overlay_rgba(
    caption: str, *, style: str = "glass_pill", pos: str = "bottom", accent_hex: str = "#4BB8E8", aspect_ratio: str = "9:16",
) -> bytes:
    """Render a transparent RGBA caption overlay PNG for universal ffmpeg compositing."""
    w, h = ASPECT_DIMS.get(aspect_ratio, (1080, 1920))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    text = (caption or "").strip()
    if not text or style == "none":
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    draw = ImageDraw.Draw(img)
    acc = hex_to_rgb(accent_hex, "#4BB8E8")
    font_size = 54 if style == "bold_pop" else 46
    font = _load_font(font_size, bold=True)
    wrap_w = (22 if style == "bold_pop" else 26) if w <= 1080 else 40
    lines = textwrap.wrap(text[:220], width=wrap_w)[:4]
    line_h = int(font_size * 1.32)
    block_h = len(lines) * line_h
    y0 = int(h * 0.16) if pos == "top" else (int((h - block_h) * 0.48) if pos == "center" else h - block_h - int(h * 0.16))
    if style == "glass_pill":
        draw.rounded_rectangle([72, y0 - 30, w - 72, y0 + block_h + 28], radius=32, fill=(8, 13, 26, 205), outline=(*acc, 210), width=4)
    elif style == "subtitle_bar":
        draw.rectangle([0, y0 - 28, w, y0 + block_h + 28], fill=(4, 6, 15, 215))
        draw.rectangle([0, y0 - 28, w, y0 - 22], fill=(*acc, 255))
    for i, ln in enumerate(lines):
        bbox = draw.textbbox((0, 0), ln, font=font)
        x, y = max(72, (w - (bbox[2] - bbox[0])) // 2), y0 + i * line_h
        if style == "bold_pop":
            draw.text((x, y), ln, fill=(255, 255, 255, 255), font=font, stroke_width=6, stroke_fill=(6, 10, 20, 245))
        else:
            draw.text((x, y), ln, fill=(244, 247, 252, 255), font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
