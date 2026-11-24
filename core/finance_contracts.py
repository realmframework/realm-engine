"""Strict Pydantic v2 contracts for Opt-In 13th Module: Solo Finance, Receipts & Invoices (Local-Only)."""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from core.contracts import StrictModel

CurrencyCode = Literal["EUR", "USD", "GBP", "CHF"]
ExpenseCategory = Literal["software", "hardware", "travel", "office", "meals", "services", "other"]
BillingCadence = Literal["monthly", "yearly"]
InvoiceStatus = Literal["draft", "sent", "paid"]
_DATE_RE = r"^(?:\d{4}-\d{2}-\d{2})?$"


class FinanceExpense(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    merchant: str = Field(..., min_length=1, max_length=140)
    amount: float = Field(..., ge=0.0, le=10_000_000.0, allow_inf_nan=False)
    currency: CurrencyCode = "EUR"
    category: ExpenseCategory = "other"
    tax_deductible: bool = True
    notes: str = Field(default="", max_length=600)
    source_doc_id: str = Field(default="", max_length=240)
    created_at: str = Field(default="", max_length=64)


class FinanceSubscription(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    name: str = Field(..., min_length=1, max_length=120)
    amount: float = Field(..., ge=0.0, le=1_000_000.0, allow_inf_nan=False)
    currency: CurrencyCode = "EUR"
    cadence: BillingCadence = "monthly"
    next_renewal: str = Field(default="", pattern=_DATE_RE)
    category: ExpenseCategory = "software"
    active: bool = True
    notes: str = Field(default="", max_length=400)


class InvoiceLineItem(StrictModel):
    description: str = Field(..., min_length=1, max_length=200)
    qty: float = Field(default=1.0, gt=0.0, le=10_000.0, allow_inf_nan=False)
    unit_price: float = Field(..., ge=0.0, le=10_000_000.0, allow_inf_nan=False)


class FinanceInvoice(StrictModel):
    id: str = Field(..., min_length=1, max_length=48)
    invoice_number: str = Field(..., min_length=1, max_length=48)
    issue_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    due_date: str = Field(default="", pattern=_DATE_RE)
    sender_name: str = Field(default="", max_length=140)
    client_name: str = Field(..., min_length=1, max_length=140)
    currency: CurrencyCode = "EUR"
    tax_rate: float = Field(default=0.0, ge=0.0, le=50.0, allow_inf_nan=False)
    status: InvoiceStatus = "draft"
    items: list[InvoiceLineItem] = Field(..., min_length=1, max_length=40)
    notes: str = Field(default="", max_length=800)
    created_at: str = Field(default="", max_length=64)


class FinanceState(StrictModel):
    schema_version: int = 1
    default_currency: CurrencyCode = "EUR"
    sender_name: str = Field(default="", max_length=140)
    expenses: list[FinanceExpense] = Field(default_factory=list, max_length=1000)
    subscriptions: list[FinanceSubscription] = Field(default_factory=list, max_length=120)
    invoices: list[FinanceInvoice] = Field(default_factory=list, max_length=400)


class ExpenseCreate(StrictModel):
    date: str = Field(default="", pattern=_DATE_RE)
    merchant: str = Field(..., min_length=1, max_length=140)
    amount: float = Field(..., ge=0.0, le=10_000_000.0, allow_inf_nan=False)
    currency: CurrencyCode = "EUR"
    category: ExpenseCategory = "other"
    tax_deductible: bool = True
    notes: str = Field(default="", max_length=600)
    source_doc_id: str = Field(default="", max_length=240)


class OcrReceiptRequest(StrictModel):
    raw_text: str = Field(default="", max_length=8000)
    source_doc_id: str = Field(default="", max_length=240)
    category: ExpenseCategory = "other"


class SubscriptionCreate(StrictModel):
    name: str = Field(..., min_length=1, max_length=120)
    amount: float = Field(..., ge=0.0, le=1_000_000.0, allow_inf_nan=False)
    currency: CurrencyCode = "EUR"
    cadence: BillingCadence = "monthly"
    next_renewal: str = Field(default="", pattern=_DATE_RE)
    category: ExpenseCategory = "software"
    notes: str = Field(default="", max_length=400)


class InvoiceCreate(StrictModel):
    invoice_number: str = Field(default="", max_length=48)
    issue_date: str = Field(default="", pattern=_DATE_RE)
    due_date: str = Field(default="", pattern=_DATE_RE)
    sender_name: str = Field(default="", max_length=140)
    client_name: str = Field(..., min_length=1, max_length=140)
    currency: CurrencyCode = "EUR"
    tax_rate: float = Field(default=0.0, ge=0.0, le=50.0, allow_inf_nan=False)
    items: list[InvoiceLineItem] = Field(..., min_length=1, max_length=40)
    notes: str = Field(default="", max_length=800)


class InvoiceStatusPatch(StrictModel):
    status: InvoiceStatus
