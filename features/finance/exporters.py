"""Branded PDF Invoice generator (fpdf2) & formula-injection-safe Tax CSV exporter."""

from __future__ import annotations

import csv
import io
from pathlib import Path

from fpdf import FPDF

from core import finance_contracts as fc
from core.pdf_fonts import draw_pdf_logo, hex_to_rgb, pdf_encode, setup_pdf_unicode_font
from features.finance.store import invoice_totals


def _safe_csv_cell(val: object) -> str:
    s = str(val or "")
    return ("'" + s) if s and s[0] in ("=", "+", "-", "@", "\t", "\r") else s


def render_invoice_pdf(inv: fc.FinanceInvoice, accent_hex: str, glow_hex: str, logo_path: Path | None) -> bytes:
    """Render a clean, branded A4 PDF Invoice using fpdf2 + optional workspace logo."""
    acc = hex_to_rgb(accent_hex, "#4BB8E8")
    _ = glow_hex
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()
    fam, uni = setup_pdf_unicode_font(pdf, "FinSans")
    pdf.set_fill_color(*acc)
    pdf.rect(0, 0, 210, 4, style="F")
    has_logo = draw_pdf_logo(pdf, logo_path, 16, 14, 14)
    pdf.set_xy(35 if has_logo else 16, 14)
    pdf.set_text_color(15, 23, 42)
    pdf.set_font(fam, "B", 18)
    pdf.cell(100, 9, pdf_encode(f"INVOICE {inv.invoice_number}", uni))
    pdf.set_xy(130, 14)
    pdf.set_font(fam, "", 10)
    pdf.set_text_color(71, 85, 105)
    pdf.cell(64, 6, pdf_encode(f"Issued: {inv.issue_date}", uni), align="R", new_x="LMARGIN", new_y="NEXT")
    if inv.due_date:
        pdf.set_x(130)
        pdf.cell(64, 6, pdf_encode(f"Due: {inv.due_date}", uni), align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(16, 36)
    pdf.set_font(fam, "B", 10)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(88, 6, pdf_encode(f"From: {inv.sender_name or 'Solo Studio'}", uni))
    pdf.cell(88, 6, pdf_encode(f"Bill To: {inv.client_name}", uni), new_x="LMARGIN", new_y="NEXT")

    pdf.ln(8)
    pdf.set_fill_color(241, 245, 249)
    pdf.set_font(fam, "B", 9.5)
    pdf.cell(106, 8, pdf_encode("Description", uni), fill=True)
    pdf.cell(20, 8, pdf_encode("Qty", uni), align="R", fill=True)
    pdf.cell(26, 8, pdf_encode("Rate", uni), align="R", fill=True)
    pdf.cell(26, 8, pdf_encode("Total", uni), align="R", fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font(fam, "", 9.5)
    for item in inv.items:
        line_tot = round(item.qty * item.unit_price, 2)
        pdf.cell(106, 7.5, pdf_encode(item.description[:64], uni))
        pdf.cell(20, 7.5, pdf_encode(f"{item.qty:g}", uni), align="R")
        pdf.cell(26, 7.5, pdf_encode(f"{item.unit_price:,.2f}", uni), align="R")
        pdf.cell(26, 7.5, pdf_encode(f"{line_tot:,.2f} {inv.currency}", uni), align="R", new_x="LMARGIN", new_y="NEXT")

    sub, tax, total = invoice_totals(inv)
    pdf.ln(5)
    for lbl, val, bold in (("Subtotal", sub, False), (f"Tax / VAT ({inv.tax_rate:g}%)", tax, False), ("Total Due", total, True)):
        pdf.set_font(fam, "B" if bold else "", 10.5 if bold else 9.5)
        pdf.cell(142, 7.5, pdf_encode(lbl, uni), align="R")
        pdf.cell(36, 7.5, pdf_encode(f"{val:,.2f} {inv.currency}", uni), align="R", new_x="LMARGIN", new_y="NEXT")

    if inv.notes.strip():
        pdf.ln(6)
        pdf.set_font(fam, "", 9)
        pdf.set_text_color(71, 85, 105)
        pdf.multi_cell(178, 5.5, pdf_encode(inv.notes.strip(), uni))

    pdf.set_xy(16, 276)
    pdf.set_font(fam, "", 8)
    pdf.set_text_color(120, 134, 154)
    pdf.cell(178, 5, pdf_encode("Generated 100% locally by REALM Engine · Personal bookkeeping document (not certified tax advice).", uni))
    return bytes(pdf.output())


def render_expenses_csv(state: fc.FinanceState) -> str:
    """Export expenses, subscriptions & invoices as one accountant-ready formula-safe CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["kind", "date", "name_or_merchant", "category_or_status", "amount", "currency", "tax_deductible", "notes"])
    for e in state.expenses:
        writer.writerow(["expense", e.date, _safe_csv_cell(e.merchant), e.category, f"{e.amount:.2f}", e.currency, "yes" if e.tax_deductible else "no", _safe_csv_cell(e.notes)])
    for s in state.subscriptions:
        writer.writerow(["subscription", s.next_renewal, _safe_csv_cell(s.name), f"{s.cadence}/{'active' if s.active else 'paused'}", f"{s.amount:.2f}", s.currency, "yes", _safe_csv_cell(s.notes)])
    for inv in state.invoices:
        _, _, tot = invoice_totals(inv)
        writer.writerow(["invoice", inv.issue_date, _safe_csv_cell(f"{inv.invoice_number} - {inv.client_name}"), inv.status, f"{tot:.2f}", inv.currency, "n/a", _safe_csv_cell(inv.notes)])
    return buf.getvalue()
