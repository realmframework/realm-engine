"""Local-only FastAPI router for Opt-In 13th Module: Solo Finance, Receipts & Invoices (Cleric)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from core import audit_log, pdf_fonts, policy
from core import finance_contracts as fc
from core import json_store as js
from core.contracts import WorkspaceConfig
from features.finance import exporters, store

_NOTICE = "Personal bookkeeping helper — not certified tax, legal, or accounting software."


def build_router(
    get_root: Callable[[], Path],
    get_config: Callable[[], WorkspaceConfig],
    doc_reader: Callable[[str], str] | None = None,
    billable_hours_fn: Callable[[str], float] | None = None,
) -> APIRouter:
    router = APIRouter(prefix="/api/finance", tags=["finance"])

    def _guard() -> tuple[Path, WorkspaceConfig, str]:
        root, cfg = get_root(), get_config()
        if policy.is_module_policy_disabled("finance_studio", root):
            raise HTTPException(status_code=403, detail="Solo Finance Studio is disabled by organization policy.")
        return root, cfg, cfg.knowledge_dir or "knowledge_base"

    def _overview(root: Path, area: str) -> dict[str, object]:
        st = store.load_state(root)
        hrs = round(float(billable_hours_fn(area)), 2) if billable_hours_fn else 0.0
        return {**st.model_dump(), "summary": store.compute_summary(st), "tracked_impact_hours": hrs, "notice": _NOTICE}

    def _mutate(fn: Callable[[fc.FinanceState], tuple[fc.FinanceState, object]], extra: dict[str, object] | None = None) -> dict[str, object]:
        root, _, area = _guard()
        with js.store_lock(store.finance_store_path(root)):
            next_st, item = fn(store.load_state(root))
            if item is None or item is False:
                raise HTTPException(status_code=404, detail="Item not found")
            store.save_state(root, next_st)
        out: dict[str, object] = {"item": item.model_dump()} if isinstance(item, BaseModel) else {"ok": bool(item)}
        if extra:
            out.update(extra)
        out["overview"] = _overview(root, area)
        return out

    @router.get("")
    def get_overview() -> dict[str, object]:
        root, _, area = _guard()
        return _overview(root, area)

    @router.post("/expenses")
    def post_expense(payload: fc.ExpenseCreate) -> dict[str, object]:
        item = fc.FinanceExpense(
            id=js.new_id("exp"), date=payload.date or js.today_iso(), merchant=payload.merchant.strip(),
            amount=round(payload.amount, 2), currency=payload.currency, category=payload.category,
            tax_deductible=payload.tax_deductible, notes=payload.notes.strip(),
            source_doc_id=payload.source_doc_id, created_at=js.utc_now(),
        )
        return _mutate(lambda st: (st.model_copy(update={"expenses": [item, *st.expenses][:1000]}), item))

    @router.post("/expenses/parse-ocr")
    def post_parse_ocr(payload: fc.OcrReceiptRequest) -> dict[str, object]:
        _guard()
        text = payload.raw_text.strip() or (doc_reader(payload.source_doc_id) if payload.source_doc_id and doc_reader else "")
        if not text:
            raise HTTPException(status_code=400, detail="Provide OCR receipt text or select an OCR'd Codex document.")
        parsed = store.parse_receipt_text(text)
        item = fc.FinanceExpense(
            id=js.new_id("exp"), date=str(parsed["date"]), merchant=str(parsed["merchant"]),
            amount=float(str(parsed["amount"])), currency=parsed["currency"],  # type: ignore[arg-type]
            category=payload.category, tax_deductible=True, notes="Imported from OCR receipt",
            source_doc_id=payload.source_doc_id, created_at=js.utc_now(),
        )
        return _mutate(lambda st: (st.model_copy(update={"expenses": [item, *st.expenses][:1000]}), item), {"parsed": parsed})

    @router.delete("/expenses/{exp_id}")
    def del_expense(exp_id: str) -> dict[str, object]:
        return _mutate(lambda st: (st.model_copy(update={"expenses": [e for e in st.expenses if e.id != exp_id]}), any(e.id == exp_id for e in st.expenses)))

    @router.post("/subscriptions")
    def post_sub(payload: fc.SubscriptionCreate) -> dict[str, object]:
        item = fc.FinanceSubscription(id=js.new_id("sub"), **payload.model_dump())
        return _mutate(lambda st: (st.model_copy(update={"subscriptions": [item, *st.subscriptions][:120]}), item))

    @router.delete("/subscriptions/{sub_id}")
    def del_sub(sub_id: str) -> dict[str, object]:
        return _mutate(lambda st: (st.model_copy(update={"subscriptions": [s for s in st.subscriptions if s.id != sub_id]}), any(s.id == sub_id for s in st.subscriptions)))

    @router.post("/invoices")
    def post_invoice(payload: fc.InvoiceCreate) -> dict[str, object]:
        def _add(st: fc.FinanceState) -> tuple[fc.FinanceState, fc.FinanceInvoice]:
            num = payload.invoice_number.strip() or f"INV-{js.today_iso()[:4]}-{len(st.invoices) + 1:03d}"
            item = fc.FinanceInvoice(
                id=js.new_id("inv"), invoice_number=num, issue_date=payload.issue_date or js.today_iso(),
                due_date=payload.due_date, sender_name=payload.sender_name.strip() or st.sender_name,
                client_name=payload.client_name.strip(), currency=payload.currency, tax_rate=payload.tax_rate,
                status="draft", items=payload.items, notes=payload.notes.strip(), created_at=js.utc_now(),
            )
            return st.model_copy(update={"invoices": [item, *st.invoices][:400], "sender_name": item.sender_name or st.sender_name}), item
        return _mutate(_add)

    @router.patch("/invoices/{inv_id}")
    def patch_invoice(inv_id: str, payload: fc.InvoiceStatusPatch) -> dict[str, object]:
        return _mutate(lambda st: (st.model_copy(update={"invoices": [i.model_copy(update={"status": payload.status}) if i.id == inv_id else i for i in st.invoices]}), any(i.id == inv_id for i in st.invoices)))

    @router.delete("/invoices/{inv_id}")
    def del_invoice(inv_id: str) -> dict[str, object]:
        return _mutate(lambda st: (st.model_copy(update={"invoices": [i for i in st.invoices if i.id != inv_id]}), any(i.id == inv_id for i in st.invoices)))

    @router.get("/invoices/{inv_id}/pdf")
    def get_invoice_pdf(inv_id: str) -> Response:
        root, cfg, area = _guard()
        inv = next((i for i in store.load_state(root).invoices if i.id == inv_id), None)
        if inv is None:
            raise HTTPException(status_code=404, detail="Invoice not found")
        raw = exporters.render_invoice_pdf(inv, cfg.theme_accent, cfg.theme_glow, pdf_fonts.find_workspace_logo(root))
        audit_log.record_audit_event(root, "finance_export", area=area, detail=f"invoice_pdf:{inv.invoice_number}")
        return Response(raw, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"', "Cache-Control": "no-store"})

    @router.get("/export.csv")
    def get_csv() -> Response:
        root, _, area = _guard()
        csv_txt = exporters.render_expenses_csv(store.load_state(root))
        audit_log.record_audit_event(root, "finance_export", area=area, detail="tax_csv")
        return Response(csv_txt.encode("utf-8"), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="realm-finance-export.csv"', "Cache-Control": "no-store"})

    return router
