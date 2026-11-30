"""Adversarial & legitimate regression tests for P0 credential ingestion and .xlsx resource bounds."""

from __future__ import annotations

import io
import json
import zipfile

import pytest

from core import credential_documents, file_types
from features.ingestion import converters, office_extractors


def _make_xlsx(shared_strings: list[str], sheet_xml: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("xl/workbook.xml", '<workbook><sheets><sheet name="Data" id="rId1"/></sheets></workbook>')
        zf.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        si_xml = "".join(f"<si><t>{s}</t></si>" for s in shared_strings)
        zf.writestr("xl/sharedStrings.xml", f"<sst>{si_xml}</sst>")
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def test_p0_credential_and_secret_detection_blocks_vaults_nested_tokens_and_code_pems() -> None:
    for secret_name in ("login_vault.json", ".channels_secrets.json", "app_secrets.yaml", "client_secret_prod.json", "service-account-dev.json"):
        assert file_types.is_secret_filename(secret_name), f"Expected secret filename: {secret_name}"
        with pytest.raises(ValueError, match="Credential"):
            converters.convert_bytes_to_markdown(secret_name, b"safe text")

    nested = json.dumps({"nested": {"telegram_bot_token": "123456:ABC-DEF"}}).encode()
    partial_env = json.dumps({"openai": "sk-test-key", "anthropic": ""}).encode()
    vault_shape = json.dumps({"schema_version": 1, "entries": [{"origin": "https://a.test", "username": "u", "password": "pw"}]}).encode()
    py_pem = b"KEY = '''-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0\n-----END PRIVATE KEY-----'''\n"
    html_pem = b"<html><body><pre>-----BEGIN RSA PRIVATE KEY-----\nabc\n-----END RSA PRIVATE KEY-----</pre></body></html>"

    for fname, raw in (("cfg.json", nested), ("keys.json", partial_env), ("export.json", vault_shape), ("util.py", py_pem), ("page.html", html_pem)):
        with pytest.raises(ValueError, match="Credential"):
            converters.convert_bytes_to_markdown(fname, raw)

    assert credential_documents.is_credential_document("notes.md", "# Regular Note\nHello world.") is False
    ok_md = converters.convert_bytes_to_markdown("helper.py", b"def add(a, b):\n    return a + b\n")
    assert "def add(a, b):" in ok_md


def test_p0_xlsx_shared_string_amplification_cap_and_member_overflow_raise_value_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(office_extractors, "MAX_XLSX_CELL_CHARS", 64)
    monkeypatch.setattr(office_extractors, "MAX_WORKBOOK_CHARS", 400)
    big_shared = "A" * 5000
    cell_xml = '<c t="s"><v>0</v></c>' * 10
    rows = f"<row>{cell_xml}</row>" * 15
    raw = _make_xlsx([big_shared], f"<worksheet><sheetData>{rows}</sheetData></worksheet>")
    _title, sections = office_extractors.extract_xlsx(raw, "Amplified")
    total_a = sum(body.count("A") for _, body in sections)
    assert 0 < total_a <= 400

    # Excess member count converts OverflowError to clean ValueError (never 500)
    many = io.BytesIO()
    with zipfile.ZipFile(many, "w", compression=zipfile.ZIP_STORED) as zf:
        for i in range(4100):
            zf.writestr(f"f{i}.txt", b"")
    for fn in (office_extractors.extract_xlsx, office_extractors.extract_pptx):
        with pytest.raises(ValueError, match="member"):
            fn(many.getvalue(), "Bomb")
