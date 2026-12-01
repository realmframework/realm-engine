"""100% local Image OCR (Apple Vision / Tesseract), optional local Ollama Vision, Scanned PDF & Audio extractors."""

from __future__ import annotations

import base64
import importlib
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import httpx
from PIL import Image
from pypdf import PdfReader

from core import local_stt
from core.runtime import is_loopback_url, ollama_base_url
from core.subprocess_utils import hidden_popen_kwargs

_MAX_IMAGE_DIM, _OCR_TIMEOUT = 3600, 30
_VISION_HINTS = ("vl", "vision", "llava", "gemma3", "minicpm-v", "moondream", "pixtral")

def _tesseract_bin() -> str | None:
    if found := shutil.which("tesseract"):
        return found
    if sys.platform == "win32":
        cands = (Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"), Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
        return next((str(c) for c in cands if c.is_file()), None)
    return None

def detect_ocr_engine() -> str:
    if sys.platform == "darwin":
        try:
            importlib.import_module("Vision")
            importlib.import_module("Quartz")
            return "macos-vision"
        except ImportError:
            pass
    return "tesseract" if _tesseract_bin() else ""

def _normalize_png_bytes(raw_bytes: bytes) -> bytes:
    with Image.open(io.BytesIO(raw_bytes)) as img:
        if img.width * img.height > 25_000_000:
            raise ValueError("Image dimensions exceed the local OCR limit.")
        rgb = img.convert("RGB")
        if max(rgb.size) > _MAX_IMAGE_DIM:
            rgb.thumbnail((_MAX_IMAGE_DIM, _MAX_IMAGE_DIM))
        buf = io.BytesIO()
        rgb.save(buf, format="PNG")
        return buf.getvalue()

def _ocr_macos_vision(png_bytes: bytes) -> str:
    try:
        foundation: Any = importlib.import_module("Foundation")
        vision: Any = importlib.import_module("Vision")
        data = foundation.NSData.dataWithBytes_length_(png_bytes, len(png_bytes))
        req = vision.VNRecognizeTextRequest.alloc().init()
        req.setRecognitionLevel_(1)
        req.setUsesLanguageCorrection_(True)
        ok, _err = vision.VNImageRequestHandler.alloc().initWithData_options_(data, {}).performRequests_error_([req], None)
        if not ok:
            return ""
        lines = [str(c[0].string() or "").strip() for obs in (req.results() or []) if (c := obs.topCandidates_(1)) and len(c) > 0]
        return "\n".join(ln for ln in lines if ln).strip()
    except Exception:
        return ""

def _ocr_tesseract(png_bytes: bytes) -> str:
    tb = _tesseract_bin()
    if not tb:
        return ""
    try:
        proc = subprocess.run([tb, "stdin", "stdout", "--psm", "6"], input=png_bytes, shell=False, capture_output=True, timeout=_OCR_TIMEOUT, check=False, **hidden_popen_kwargs())
        return proc.stdout.decode("utf-8", errors="replace").strip() if proc.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""

def describe_with_local_vision(png_bytes: bytes) -> str:
    """Optionally enrich sparse/diagram images using an already-installed loopback Ollama vision model."""
    base = ollama_base_url()
    if not is_loopback_url(base):
        return ""
    try:
        with httpx.Client(trust_env=False, follow_redirects=False, timeout=2.0) as client:
            tags = client.get(f"{base}/api/tags")
            models = (tags.json().get("models") or []) if tags.status_code == 200 else []
            v_model = next((str(m.get("name") or "") for m in models if isinstance(m, dict) and any(h in str(m.get("name") or "").lower() for h in _VISION_HINTS)), "")
            if not v_model:
                return ""
            res = client.post(
                f"{base}/api/generate",
                json={"model": v_model, "prompt": "Describe this image concisely and transcribe any visible text, labels, or numbers.", "images": [base64.b64encode(png_bytes).decode("ascii")], "stream": False},
                timeout=25.0,
            )
            return str(res.json().get("response") or "").strip()[:2400] if res.status_code == 200 and isinstance(res.json(), dict) else ""
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        return ""


def ocr_image_bytes(raw_bytes: bytes) -> tuple[str, str]:
    """Run Tier A offline OS/CLI OCR on raw image bytes, returning (text, engine_name)."""
    png = _normalize_png_bytes(raw_bytes)
    eng = detect_ocr_engine()
    if eng == "macos-vision" and (txt := _ocr_macos_vision(png)):
        return txt, "macos-vision"
    if txt := _ocr_tesseract(png):
        return txt, "tesseract"
    return "", eng or "none"


def extract_image_markdown(raw_bytes: bytes, fallback_title: str) -> tuple[str, list[tuple[str, str]]]:
    """Convert an uploaded image/screenshot/receipt into structured Markdown sections."""
    png = _normalize_png_bytes(raw_bytes)
    txt, eng = ocr_image_bytes(png)
    sections: list[tuple[str, str]] = [(f"Extracted Text ({eng})", txt)] if txt else []
    if len(txt) < 80 and (desc := describe_with_local_vision(png)):
        sections.append(("Visual Description (Local Vision)", desc))
    if not sections:
        sections.append(("Image Imported", "No readable text was detected automatically. Install Tesseract or a local Ollama vision model (e.g. gemma3 / qwen2.5vl) for image understanding."))
    return fallback_title, sections


def ocr_scanned_pdf(reader: PdfReader, max_pages: int = 20) -> list[tuple[str, str]]:
    """Rescue image-only scanned PDFs by running local OCR on embedded page images."""
    if not detect_ocr_engine():
        return []
    out: list[tuple[str, str]] = []
    for idx, page in enumerate(reader.pages[:max_pages], 1):
        page_texts: list[str] = []
        try:
            for img in getattr(page, "images", []) or []:
                if (raw := getattr(img, "data", b"")) and (txt := ocr_image_bytes(raw)[0]):
                    page_texts.append(txt)
        except Exception:
            continue
        if page_texts:
            out.append((f"Page {idx} (OCR)", "\n\n".join(page_texts)))
    return out


def extract_audio_markdown(raw_bytes: bytes, filename: str, fallback_title: str) -> tuple[str, list[tuple[str, str]]]:
    """Transcribe an uploaded voice memo or meeting audio locally into Markdown sections."""
    txt, eng = local_stt.transcribe_audio_bytes(raw_bytes, filename=filename)
    if txt:
        return fallback_title, [(f"Transcript ({eng})", txt)]
    hint = str(local_stt.detect_local_stt().get("install_hint") or "brew install whisper-cpp")
    return fallback_title, [("Audio Imported (Local Whisper Needed)", f"No local Whisper engine detected to transcribe `{filename}`. Install one locally (`{hint}`) and re-upload.")]
