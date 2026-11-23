"""Zero-dependency 4:5 PDF Carousel, PNG Quote/Thumbnail Cards (fpdf2 + Pillow) & Asset Pack ZIP."""

from __future__ import annotations

import io
import textwrap
import zipfile
from pathlib import Path

from fpdf import FPDF
from PIL import Image, ImageDraw, ImageFont

from core import social_contracts as sc
from core.db import atomic_write_bytes
from core.pdf_fonts import draw_pdf_logo, hex_to_rgb, pdf_encode, setup_pdf_unicode_font


def _slides_for_post(post: sc.SocialPost, brand_name: str) -> list[sc.CarouselSlide]:
    if post.carousel_slides:
        return post.carousel_slides
    paras = [p.strip() for p in post.content.split("\n\n") if p.strip()][:6]
    if not paras:
        return [sc.CarouselSlide(heading=post.title[:90], body="Ready for your carousel copy.", footer_tag=brand_name[:40] or "1/1")]
    return [sc.CarouselSlide(heading=post.title[:90] if i == 0 else f"Takeaway {i}", body=p[:360], footer_tag=f"{brand_name[:24] + ' · ' if brand_name else ''}{i + 1}/{len(paras)}") for i, p in enumerate(paras)]


def render_carousel_pdf(post: sc.SocialPost, accent_hex: str, glow_hex: str, logo_path: Path | None, brand_name: str = "") -> bytes:
    """Render a crisp 4:5 (1080x1350 aspect) LinkedIn / Instagram PDF Carousel via fpdf2."""
    slides = _slides_for_post(post, brand_name)
    acc, glow = hex_to_rgb(accent_hex, "#4BB8E8"), hex_to_rgb(glow_hex, "#6366F1")
    pdf = FPDF(orientation="P", unit="mm", format=(216.0, 270.0))
    pdf.set_auto_page_break(auto=False)
    fam, uni = setup_pdf_unicode_font(pdf, "SocialSans")
    for idx, sl in enumerate(slides, 1):
        pdf.add_page()
        pdf.set_fill_color(11, 16, 32)
        pdf.rect(0, 0, 216, 270, style="F")
        pdf.set_fill_color(*acc)
        pdf.rect(0, 0, 216, 5, style="F")
        pdf.set_fill_color(*glow)
        pdf.rect(0, 266, 216, 4, style="F")
        draw_pdf_logo(pdf, logo_path, 18, 18, 14)
        pdf.set_xy(18, 18)
        pdf.set_text_color(*acc)
        pdf.set_font(fam, "B", 11)
        pdf.cell(180, 8, pdf_encode(f"{idx:02d} / {len(slides):02d}", uni), align="R")
        pdf.set_xy(18, 56 if idx == 1 else 46)
        pdf.set_text_color(238, 242, 248)
        pdf.set_font(fam, "B", 26 if idx == 1 else 22)
        pdf.multi_cell(180, 12, pdf_encode(sl.heading, uni), new_x="LMARGIN", new_y="NEXT")
        pdf.set_xy(18, max(pdf.get_y() + 10, 104))
        pdf.set_text_color(192, 206, 224)
        pdf.set_font(fam, "", 15)
        pdf.multi_cell(180, 9.5, pdf_encode(sl.body, uni), new_x="LMARGIN", new_y="NEXT")
        pdf.set_xy(18, 244)
        pdf.set_text_color(130, 148, 174)
        pdf.set_font(fam, "", 10)
        pdf.cell(180, 8, pdf_encode(sl.footer_tag or brand_name or post.platform.upper(), uni))
    return bytes(pdf.output())


def _load_pil_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ):
        if Path(p).is_file():
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_social_graphic_png(
    heading: str, body: str, footer: str, *, preset: str = "quote_4x5",
    accent_hex: str = "#4BB8E8", glow_hex: str = "#6366F1", dark_style: bool = True,
) -> bytes:
    """Render a crisp PNG Quote Card (4:5 / 1:1) or Thumbnail (16:9) via Pillow."""
    dims = {"quote_4x5": (1080, 1350), "square_1x1": (1080, 1080), "thumb_16x9": (1920, 1080), "reel_9x16": (1080, 1920)}
    w, h = dims.get(preset, (1080, 1350))
    bg = (11, 16, 32) if dark_style else (246, 248, 252)
    fg = (238, 242, 248) if dark_style else (15, 23, 42)
    muted = (160, 176, 200) if dark_style else (71, 85, 105)
    acc, glow = hex_to_rgb(accent_hex, "#4BB8E8"), hex_to_rgb(glow_hex, "#6366F1")
    img = Image.new("RGB", (w, h), bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, w, 18], fill=acc)
    draw.rectangle([0, h - 14, w, h], fill=glow)
    pad = int(w * 0.085)
    draw.rounded_rectangle([pad - 24, int(h * 0.12), w - pad + 24, int(h * 0.86)], radius=32, outline=acc, width=3)
    h_font = _load_pil_font(66 if w >= 1200 else 58)
    b_font = _load_pil_font(40 if w >= 1200 else 36)
    f_font = _load_pil_font(28)
    y = int(h * 0.18)
    for ln in textwrap.wrap(heading.strip() or "REALM Studio", width=26 if w < 1400 else 34)[:4]:
        draw.text((pad, y), ln, fill=fg, font=h_font)
        y += 76
    y += 28
    for ln in textwrap.wrap(body.strip()[:360], width=36 if w < 1400 else 52)[:8]:
        draw.text((pad, y), ln, fill=muted, font=b_font)
        y += 52
    draw.text((pad, int(h * 0.80)), (footer.strip() or "REALM Studio")[:60], fill=acc, font=f_font)
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def write_export_bytes(dest: Path, raw: bytes) -> None:
    if dest.is_symlink():
        raise ValueError("Export target cannot be a symbolic link.")
    atomic_write_bytes(dest, raw)


def build_asset_pack_zip(post: sc.SocialPost, srt_text: str, pdf_bytes: bytes, png_bytes: bytes) -> bytes:
    """Package copy, captions, PDF Carousel & PNG Graphic into one ready-to-post .zip."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("post-copy.txt", f"{post.title}\nPlatform: {post.platform}\n\n{post.content}\n")
        if srt_text.strip():
            zf.writestr("captions.srt", srt_text)
        zf.writestr("carousel-4x5.pdf", pdf_bytes)
        zf.writestr("quote-card.png", png_bytes)
    return buf.getvalue()
