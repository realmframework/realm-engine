"""Tests for Opt-In 13th Module: Solo Finance, Receipts & Invoices (OCR, PDF, formula-safe CSV, policy)."""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from core.contracts import WorkspaceConfig
from features.finance import router as finance_router
from features.finance import store


def _make_client(tmp_path: Path, hours: float = 12.5) -> TestClient:
    app = FastAPI()
    cfg = WorkspaceConfig(knowledge_dir="knowledge_base")
    docs = {"receipt_1": "Cafe Aurora Berlin\nDatum: 14.03.2026\nTotal: 42,80 EUR\n"}
    app.include_router(finance_router.build_router(lambda: tmp_path, lambda: cfg, lambda d: docs.get(d, ""), lambda _a: hours))
    return TestClient(app)


def test_parse_receipt_text_supports_eu_and_usd_formats() -> None:
    eu = store.parse_receipt_text("DB Fernverkehr AG\n15.04.2026\nGesamtbetrag: 89,90 €")
    assert eu["merchant"] == "DB Fernverkehr AG"
    assert eu["date"] == "2026-04-15"
    assert eu["currency"] == "EUR"
    assert eu["amount"] == 89.90

    us = store.parse_receipt_text("Cloud Hosting Inc\n2026-05-02\nTotal: $149.00")
    assert us["merchant"] == "Cloud Hosting Inc"
    assert us["date"] == "2026-05-02"
    assert us["currency"] == "USD"
    assert us["amount"] == 149.0


def test_finance_crud_ocr_invoice_pdf_and_formula_safe_csv(tmp_path: Path) -> None:
    client = _make_client(tmp_path, hours=18.25)
    ov = client.get("/api/finance")
    assert ov.status_code == 200
    assert ov.json()["tracked_impact_hours"] == 18.25
    assert "not certified tax" in ov.json()["notice"].lower()

    # Manual expense with spreadsheet formula injection payload in merchant + notes
    e_res = client.post("/api/finance/expenses", json={
        "merchant": "=HYPERLINK(\"http://evil\",\"Click\")",
        "amount": 59.5,
        "currency": "EUR",
        "category": "software",
        "tax_deductible": True,
        "notes": "+cmd|' /C calc'!A0",
    })
    assert e_res.status_code == 200
    exp_id = e_res.json()["item"]["id"]

    # Strict 0o600 local-only file permission on POSIX
    fp = store.finance_store_path(tmp_path)
    assert fp.is_file()
    if os.name != "nt":
        assert (fp.stat().st_mode & 0o777) == 0o600

    # Parse OCR from Codex document ID
    ocr = client.post("/api/finance/expenses/parse-ocr", json={"source_doc_id": "receipt_1", "category": "travel"})
    assert ocr.status_code == 200
    assert ocr.json()["parsed"]["merchant"] == "Cafe Aurora Berlin"
    assert ocr.json()["parsed"]["amount"] == 42.8

    # Subscription monthly & annual rollup
    s1 = client.post("/api/finance/subscriptions", json={"name": "Domain Registrar", "amount": 24.0, "currency": "EUR", "cadence": "yearly"})
    s2 = client.post("/api/finance/subscriptions", json={"name": "VPS Box", "amount": 10.0, "currency": "EUR", "cadence": "monthly"})
    assert s1.status_code == 200 and s2.status_code == 200
    assert s2.json()["overview"]["summary"]["subscriptions_monthly"] == 12.0
    assert s2.json()["overview"]["summary"]["subscriptions_yearly"] == 144.0

    # Invoice creation, status transition & branded PDF
    inv = client.post("/api/finance/invoices", json={
        "sender_name": "Studio Luis",
        "client_name": "Acme GmbH",
        "currency": "EUR",
        "tax_rate": 19.0,
        "items": [{"description": "Architecture Advisory", "qty": 10.0, "unit_price": 120.0}],
    })
    assert inv.status_code == 200
    inv_id = inv.json()["item"]["id"]
    assert inv.json()["overview"]["summary"]["invoices_open"] == 1428.0

    paid = client.patch(f"/api/finance/invoices/{inv_id}", json={"status": "paid"})
    assert paid.status_code == 200
    assert paid.json()["overview"]["summary"]["invoices_paid"] == 1428.0

    pdf = client.get(f"/api/finance/invoices/{inv_id}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    # Formula-injection-safe Tax CSV
    csv_res = client.get("/api/finance/export.csv")
    assert csv_res.status_code == 200
    assert "'=HYPERLINK" in csv_res.text
    assert "'+cmd|" in csv_res.text

    # Delete cleanup
    assert client.delete(f"/api/finance/expenses/{exp_id}").status_code == 200
    assert client.delete(f"/api/finance/subscriptions/{s1.json()['item']['id']}").status_code == 200
    assert client.delete(f"/api/finance/invoices/{inv_id}").status_code == 200


def test_finance_policy_disabled_returns_403(tmp_path: Path) -> None:
    (tmp_path / "policy.json").write_text(json.dumps({"disabled_modules": ["finance_studio"]}), encoding="utf-8")
    client = _make_client(tmp_path)
    assert client.get("/api/finance").status_code == 403
