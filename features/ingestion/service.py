"""Document ingestion service for the AI Engineering Knowledge Engine."""

import csv
import os
from collections import Counter
from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from pypdf.errors import PdfReadError

from core.contracts import KnowledgeChunk
from core.file_types import CODE_EXTENSIONS, IGNORED_DIRS, is_ignored_relpath
from features.ingestion.anonymizer import anonymize_text
from features.ingestion.converters import (
    SUPPORTED_EXTENSIONS,
    convert_bytes_to_markdown,
    convert_file_to_chunks,
)
from features.ingestion.embedder import (
    DEFAULT_EMBED_MODEL,
    DEFAULT_OLLAMA_EMBED_URL,
    embed_chunk,
    embed_text,
    hydrate_embeddings,
)
from features.ingestion.parser import parse_markdown_file

__all__ = [
    "DEFAULT_EMBED_MODEL",
    "DEFAULT_OLLAMA_EMBED_URL",
    "SUPPORTED_EXTENSIONS",
    "anonymize_text",
    "convert_bytes_to_markdown",
    "convert_file_to_chunks",
    "embed_chunk",
    "embed_text",
    "hydrate_embeddings",
    "ingest_directory",
    "parse_markdown_file",
]


def _walk_supported_files(dir_path: Path, resolved_root: Path) -> list[Path]:
    """Walk ``dir_path`` pruning dot, dependency, build, and symlinked directories before descending."""
    found: list[Path] = []
    for root_str, dirs, files in os.walk(dir_path, topdown=True, followlinks=False):
        cur = Path(root_str)
        dirs[:] = sorted(
            d for d in dirs
            if not d.startswith(".") and d.lower() not in IGNORED_DIRS and not (cur / d).is_symlink()
        )
        for fname in sorted(files):
            path = cur / fname
            if path.suffix.lower() not in SUPPORTED_EXTENSIONS or path.is_symlink():
                continue
            rel = path.relative_to(dir_path)
            if is_ignored_relpath(rel) or not path.is_file():
                continue
            if path.resolve().is_relative_to(resolved_root):
                found.append(path)
    return found


def ingest_directory(dir_path: Path, *, read_only: bool = False) -> list[KnowledgeChunk]:
    """Recursively parse all supported files under ``dir_path``, pruning dot/build/secret dirs."""
    resolved_root = dir_path.absolute()
    dir_path = resolved_root
    all_files = _walk_supported_files(dir_path, resolved_root)
    md_stems = {p.relative_to(dir_path).with_suffix("").as_posix().casefold() for p in all_files if p.suffix.lower() == ".md"}
    non_md_counts = Counter(p.relative_to(dir_path).with_suffix("").as_posix().casefold() for p in all_files if p.suffix.lower() != ".md")
    chunks: list[KnowledgeChunk] = []
    for path in all_files:
        ext = path.suffix.lower()
        rel_stem = path.relative_to(dir_path).with_suffix("").as_posix()
        stem_key = rel_stem.casefold()
        if ext != ".md" and ext not in CODE_EXTENSIONS and stem_key in md_stems:
            continue
        need_suffix = ext != ".md" and (non_md_counts[stem_key] > 1 or stem_key in md_stems)
        stem_override = f"{rel_stem}__{ext.lstrip('.')}" if need_suffix else None
        try:
            chunks.extend(convert_file_to_chunks(path, knowledge_dir=dir_path, read_only=read_only, stem_override=stem_override))
        except (OSError, UnicodeError, ValueError, BadZipFile, ParseError, PdfReadError, csv.Error, EOFError, KeyError):
            continue
    return chunks
