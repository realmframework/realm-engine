"""Universal document, code, image (OCR) & audio (Whisper) converters for the ingestion slice."""

import html
import io
import re
import zipfile
from contextlib import suppress
from html.parser import HTMLParser
from pathlib import Path

from core import file_types as ft
from core.archive_limits import check_zip_member_count, read_zip_xml
from core.contained_io import approved_directory, read_contained_file
from core.contracts import KnowledgeChunk
from core.credential_documents import is_credential_document
from core.db import atomic_write_text
from core.file_types import SUPPORTED_EXTENSIONS
from features.ingestion import topics as _topics
from features.ingestion import vision_ocr
from features.ingestion.code_extractor import extract_code
from features.ingestion.office_extractors import extract_csv, extract_pptx, extract_xlsx
from features.ingestion.parser import parse_markdown_text
from features.ingestion.pdf_extractor import extract_pdf
from features.ingestion.topics import infer_document_tags, repair_directory_topics

__all__ = ["SUPPORTED_EXTENSIONS", "convert_bytes_to_markdown", "convert_file_to_chunks", "infer_document_tags", "repair_directory_topics"]
SECTION_CHAR_TARGET, MAX_DOCX_XML_BYTES, MAX_LOCAL_INGEST_BYTES = 1200, 20 * 1024 * 1024, 15 * 1024 * 1024


def _title_from_stem(filename: str) -> str:
    return Path(filename).stem.replace("_", " ").replace("-", " ").strip().title() or "Untitled Document"
def _chunk_paragraphs(paragraphs: list[str], target_chars: int = SECTION_CHAR_TARGET) -> list[tuple[str, str]]:
    cleaned = [p.strip() for p in paragraphs if p.strip()]
    if not cleaned:
        return [("Overview", "No extractable text content.")]
    sections, bucket, bucket_len = [], [], 0
    for para in cleaned:
        if bucket and bucket_len + len(para) > target_chars:
            sections.append(("Overview" if not sections and len(cleaned) == len(bucket) else f"Section {len(sections) + 1}", "\n\n".join(bucket)))
            bucket, bucket_len = [], 0
        bucket.append(para)
        bucket_len += len(para)
    if bucket:
        sections.append(("Overview" if not sections else f"Section {len(sections) + 1}", "\n\n".join(bucket)))
    return sections
def _extract_html(raw_text: str, fallback_title: str) -> tuple[str, list[tuple[str, str]]]:
    m = re.search(r"<title[^>]*>(.*?)</title>", raw_text, flags=re.IGNORECASE | re.DOTALL)
    title = html.unescape(m.group(1)).strip() if m else fallback_title
    cleaned, blocks = re.sub(r"<(script|style)[^>]*>[\s\S]*?</\1>", " ", raw_text, flags=re.IGNORECASE), []

    class _Extractor(HTMLParser):
        def handle_data(self, data: str) -> None:
            if data.strip():
                blocks.append(data.strip())

    _Extractor().feed(cleaned)
    return (title or fallback_title), _chunk_paragraphs(blocks)


def _extract_docx(raw_bytes: bytes, fallback_title: str) -> tuple[str, list[tuple[str, str]]]:
    try:
        check_zip_member_count(raw_bytes, 4096)
    except OverflowError as exc:
        raise ValueError("DOCX archive contains too many members") from exc
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as archive:
        root = read_zip_xml(archive, "word/document.xml", MAX_DOCX_XML_BYTES, [0], MAX_DOCX_XML_BYTES)
    title, sections, cur_h, cur_p = fallback_title, [], None, []
    for elem in root.iter():
        if not elem.tag.endswith("}p") and elem.tag != "p":
            continue
        styles = [v.lower() for c in elem.iter() if c.tag.endswith("}pStyle") or c.tag == "pStyle" for k, v in c.attrib.items() if k.endswith("val")]
        style_val = styles[0] if styles else ""
        line = "".join(n.text for n in elem.iter() if (n.tag.endswith("}t") or n.tag == "t") and n.text).strip()
        if not line:
            continue
        if "title" in style_val and title == fallback_title:
            title = line
        elif "heading" in style_val:
            if cur_p:
                sections.append((cur_h or "Overview", "\n\n".join(cur_p)))
                cur_p = []
            cur_h = line
        else:
            cur_p.append(line)
    if cur_h and cur_p:
        sections.append((cur_h, "\n\n".join(cur_p)))
    elif not sections:
        sections = _chunk_paragraphs(cur_p)
    return title, sections


def convert_bytes_to_markdown(filename: str, raw_bytes: bytes, tags: list[str] | None = None) -> str:
    """Convert raw document, image (OCR), audio (Whisper), or source-code bytes into structured Markdown."""
    ext = Path(filename).suffix.lower()
    if ext not in ft.SUPPORTED_EXTENSIONS and ext not in ft.UPLOAD_MEDIA_EXTENSIONS:
        raise ValueError(f"Unsupported file extension: {ext}")
    source = raw_bytes.decode("utf-8", errors="replace").lstrip("\ufeff") if ext in (ft.EDITABLE_TEXT_EXTENSIONS | {".csv", ".tsv"}) else ""
    if is_credential_document(filename, source):
        raise ValueError("Credential files cannot be imported or indexed.")
    fb = _title_from_stem(filename)
    if ext == ".md":
        text = source.strip()
        return _topics.normalize_document_tags(text if text.startswith(("#", "---\n", "---\r\n")) else f"# {fb}\n\n## Overview\n{text}", filename, tags)
    if ext in ft.IMAGE_EXTENSIONS:
        title, sections = vision_ocr.extract_image_markdown(raw_bytes, fb)
        tags = list(dict.fromkeys([*(tags or []), "ocr", "image"]))
    elif ext in ft.AUDIO_EXTENSIONS:
        title, sections = vision_ocr.extract_audio_markdown(raw_bytes, filename, fb)
        tags = list(dict.fromkeys([*(tags or []), "transcript", "audio"]))
    elif (code_lang := ft.CODE_LANG_BY_EXT.get(ext)):
        title, sections = extract_code(raw_bytes.decode("utf-8", errors="replace"), Path(filename).name, code_lang)
        tags = list(dict.fromkeys([*(tags or []), code_lang, "code"]))
    elif ext == ".txt":
        title, sections = fb, _chunk_paragraphs([p.strip() for p in re.split(r"\n\s*\n", raw_bytes.decode("utf-8", errors="replace")) if p.strip()])
    elif ext == ".html":
        title, sections = _extract_html(raw_bytes.decode("utf-8", errors="replace"), fb)
    elif ext == ".docx":
        title, sections = _extract_docx(raw_bytes, fb)
    elif ext in {".csv", ".tsv"}:
        title, sections = extract_csv(raw_bytes, fb, delimiter="\t" if ext == ".tsv" else ",")
    elif ext == ".xlsx":
        title, sections = extract_xlsx(raw_bytes, fb)
    elif ext == ".pptx":
        title, sections = extract_pptx(raw_bytes, fb)
    else:
        title, sections = extract_pdf(raw_bytes, fb)
    sec_blocks = "\n\n".join(f"## {heading}\n{body}" for heading, body in sections)
    rendered = _topics.normalize_document_tags(f"# {title}\n\n{sec_blocks}\n", filename, tags)
    if is_credential_document(filename, rendered):
        raise ValueError("Credential files cannot be imported or indexed.")
    return rendered


def convert_file_to_chunks(file_path: Path, tags: list[str] | None = None, knowledge_dir: Path | None = None, *, read_only: bool = False, stem_override: str | None = None) -> list[KnowledgeChunk]:
    """Parse any supported document file into KnowledgeChunks without mutating read-only vaults."""
    relative = file_path.relative_to(knowledge_dir) if knowledge_dir else Path(file_path.name)
    raw = read_contained_file(knowledge_dir or approved_directory(file_path.parent), relative, MAX_LOCAL_INGEST_BYTES)
    stem = stem_override or relative.with_suffix("").as_posix()
    if file_path.suffix.lower() == ".md":
        original = raw.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        if is_credential_document(file_path.name, original):
            return []
        normalized = _topics.normalize_document_tags(original, file_path.name)
        if not read_only and _topics.has_placeholder_tags(original) and normalized != original:
            with suppress(OSError, ValueError):
                atomic_write_text(file_path, normalized)
        return parse_markdown_text(normalized, stem, str(file_path))
    return parse_markdown_text(convert_bytes_to_markdown(file_path.name, raw, tags=tags), stem, str(file_path))
