"""Batch 3 (P2) regression tests for Apple Health ZIP error handling."""

from __future__ import annotations

from pathlib import Path

import pytest

from features.health import importers as health_importers


def test_health_importer_converts_corrupt_zip_to_value_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="ZIP"):
        health_importers.import_health_bytes(tmp_path, "bad.zip", b"PK\x03\x04corrupt")
