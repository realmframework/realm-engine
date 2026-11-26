"""Extract PDF text within page, stream, and output limits."""

import io

from pypdf import PdfReader, apply_configuration

from features.ingestion import vision_ocr

_MAX_STREAM_BYTES = 8_000_000
_MAX_TEXT_CHARS = 2_000_000
_MAX_PAGES = 400


def extract_pdf(raw_bytes: bytes, fallback_title: str) -> tuple[str, list[tuple[str, str]]]:
    sections: list[tuple[str, str]] = []
    remaining = _MAX_TEXT_CHARS
    with apply_configuration(
        maximum_declared_stream_length=_MAX_STREAM_BYTES,
        array_based_stream_maximum_output_length=_MAX_STREAM_BYTES,
        jbig2_maximum_output_length=_MAX_STREAM_BYTES,
        lzw_maximum_output_length=_MAX_STREAM_BYTES,
        run_length_maximum_output_length=_MAX_STREAM_BYTES,
        zlib_maximum_output_length=_MAX_STREAM_BYTES,
        brotli_maximum_output_length=_MAX_STREAM_BYTES,
        stream_decoding_work_maximum_length=16_000_000,
        stream_parsing_work_maximum_count=120_000,
        page_tree_maximum_entries=2000,
        xform_maximum_invocations_per_extraction=500,
    ):
        reader = PdfReader(io.BytesIO(raw_bytes), root_object_recovery_limit=1000, xref_stream_maximum_entries=100_000)
        if len(reader.pages) > _MAX_PAGES:
            raise ValueError(f"PDF exceeds the {_MAX_PAGES}-page import limit.")
        for index, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if len(text) > remaining:
                raise ValueError("PDF exceeds the extracted text limit.")
            if text:
                sections.append((f"Page {index}", text))
                remaining -= len(text)
        if not sections:
            sections = vision_ocr.ocr_scanned_pdf(reader)
    return fallback_title, sections or [("Page 1", "No extractable text content.")]
