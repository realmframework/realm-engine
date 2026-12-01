"""Strict local-only Solo Finance Studio persistence (0o600), OCR receipt parser & rollups."""

from __future__ import annotations

import os
import re
from contextlib import suppress
from pathlib import Path

from core import finance_contracts as fc
from core import json_store as js
from core.db import atomic_write_text, backup_corrupt_file

_ISO_DATE_RE = re.compile(r"\b(20\d{2}-\d{2}-\d{2})\b")
_EU_DATE_RE = re.compile(r"\b(\d{2})[./](\d{2})[./](20\d{2})\b")
_TOTAL_RE = re.compile(r"(?:total|summe|gesamt|amount|betrag|subtotal)[^\d]{0,16}(\d{1,6}(?:[.,]\d{2}))", re.IGNORECASE)
_ANY_AMT_RE = re.compile(r"(?:€|\$|£|EUR|USD|GBP|CHF)\s*(\d{1,6}(?:[.,]\d{2}))|(\d{1,6}(?:[.,]\d{2}))\s*(?:€|\$|£|EUR|USD|GBP|CHF)", re.IGNORECASE)


def finance_store_path(root: Path) -> Path:
    """Return owner-only strict local finance store at <root>/modules/finance_studio/finance.json."""
    base = root.resolve()
    target = (base / "modules" / "finance_studio" / "finance.json").resolve()
    if not target.is_relative_to(base) or target.is_symlink() or target.parent.is_symlink():
        raise ValueError("Finance store path cannot be a symbolic link or escape data root.")
    return target


def load_state(root: Path) -> fc.FinanceState:
    path = finance_store_path(root)
    if not path.is_file():
        return fc.FinanceState()
    try:
        return fc.FinanceState.model_validate_json(path.read_text(encoding="utf-8"))
    except ValueError:
        backup_corrupt_file(path)
        return fc.FinanceState()
    except OSError:
        return fc.FinanceState()


def save_state(root: Path, state: fc.FinanceState) -> fc.FinanceState:
    path = finance_store_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(path, state.model_dump_json(indent=2))
    if os.name != "nt":
        with suppress(OSError):
            os.chmod(path, 0o600)
    return state


def parse_receipt_text(raw_text: str) -> dict[str, object]:
    """Deterministically extract merchant, ISO date, currency & total from OCR'd receipt text."""
    text = (raw_text or "").strip()
    lines = [ln.strip(" #-*:") for ln in text.splitlines() if ln.strip(" #-*:") and not ln.strip().startswith("##")]
    merchant = next((ln[:100] for ln in lines if len(ln) >= 2 and not re.fullmatch(r"[\d.,/ :-]+", ln)), "Receipt Expense")
    iso_date = js.today_iso()
    if m_iso := _ISO_DATE_RE.search(text):
        iso_date = m_iso.group(1)
    elif m_eu := _EU_DATE_RE.search(text):
        d, mo, y = m_eu.groups()
        if 1 <= int(mo) <= 12 and 1 <= int(d) <= 31:
            iso_date = f"{y}-{mo}-{d}"
    low = text.lower()
    currency: fc.CurrencyCode = "USD" if ("$" in text or "usd" in low) else ("GBP" if ("£" in text or "gbp" in low) else ("CHF" if "chf" in low else "EUR"))
    amount = 0.0
    if m_tot := _TOTAL_RE.search(text):
        amount = float(m_tot.group(1).replace(",", "."))
    else:
        found = [float((a or b).replace(",", ".")) for a, b in _ANY_AMT_RE.findall(text) if (a or b)]
        if found:
            amount = max(found)
    return {"merchant": merchant, "date": iso_date, "currency": currency, "amount": round(amount, 2)}


def invoice_totals(inv: fc.FinanceInvoice) -> tuple[float, float, float]:
    sub = round(sum(it.qty * it.unit_price for it in inv.items), 2)
    tax = round(sub * (inv.tax_rate / 100.0), 2)
    return sub, tax, round(sub + tax, 2)


def compute_summary(state: fc.FinanceState) -> dict[str, object]:
    year = js.today_iso()[:4]
    exp_ytd = round(sum(e.amount for e in state.expenses if e.date.startswith(year)), 2)
    exp_deduct = round(sum(e.amount for e in state.expenses if e.tax_deductible and e.date.startswith(year)), 2)
    sub_mo = round(sum((s.amount / 12.0 if s.cadence == "yearly" else s.amount) for s in state.subscriptions if s.active), 2)
    inv_paid = round(sum(invoice_totals(i)[2] for i in state.invoices if i.status == "paid"), 2)
    inv_open = round(sum(invoice_totals(i)[2] for i in state.invoices if i.status != "paid"), 2)
    return {
        "year": year, "currency": state.default_currency,
        "expenses_ytd": exp_ytd, "deductible_ytd": exp_deduct,
        "subscriptions_monthly": sub_mo, "subscriptions_yearly": round(sub_mo * 12.0, 2),
        "invoices_paid": inv_paid, "invoices_open": inv_open,
    }
