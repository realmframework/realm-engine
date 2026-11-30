"""Batch 3 (P2) regression tests for DOCX DTD/ENTITY and member-limit hardening."""

from __future__ import annotations

import io
import zipfile

import pytest

from features.ingestion import converters


def test_docx_blocks_xml_dtd_declarations() -> None:
    docx_buf = io.BytesIO()
    with zipfile.ZipFile(docx_buf, "w") as zf:
        zf.writestr("word/document.xml", '<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY x "y">]><w:document xmlns:w="x"/>')
    with pytest.raises(ValueError):
        converters.convert_bytes_to_markdown("evil.docx", docx_buf.getvalue())
