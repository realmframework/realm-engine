"""Batch 3 (P2) regression tests for Blueprint Pack archive preflight, duplicates & credential checks."""

from __future__ import annotations

import io
import zipfile

import pytest

from features.creator_packs import codec as pack_codec


def test_blueprint_pack_rejects_duplicates_and_credentials() -> None:
    valid_manifest = '{"pack_id":"demo-pack","name":"Demo","summary":"Safe pack"}'
    dup_buf = io.BytesIO()
    with zipfile.ZipFile(dup_buf, "w") as zf:
        zf.writestr("pack.json", valid_manifest)
        zf.writestr("PACK.JSON", valid_manifest)
    with pytest.raises(ValueError, match="Duplicate"):
        pack_codec.parse_pack_zip(dup_buf.getvalue())

    cred_buf = io.BytesIO()
    with zipfile.ZipFile(cred_buf, "w") as zf:
        zf.writestr("pack.json", valid_manifest)
        zf.writestr("skills/demo/SKILL.md", "---\nname: demo\ndescription: x\n---\n-----BEGIN OPENSSH PRIVATE KEY-----\nabc")
    with pytest.raises(ValueError, match="Credential"):
        pack_codec.parse_pack_zip(cred_buf.getvalue())
