from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from app.models.rent import InvoiceStatus, PaymentMethod


class RentInvoiceOut(BaseModel):
    id: int
    lease_id: int | None
    period: str
    tenant_name: str | None = None
    unit_number: str | None = None
    amount: float
    late_fee: float
    due_date: date
    status: InvoiceStatus
    generated_at: datetime
    amount_paid: float
    amount_due: float

    class Config:
        from_attributes = True


class GenerateInvoicesRequest(BaseModel):
    period: str  # "DD-MM-YYYY"; legacy "YYYY-MM" remains accepted
    due_day: int = 5
    tenant_name: str | None = None
    unit_id: int | None = None
    amount: float | None = None


class PaymentCreate(BaseModel):
    invoice_id: int
    amount: float
    method: PaymentMethod = PaymentMethod.cash
    reference: Optional[str] = None
    notes: Optional[str] = None


class PaymentOut(BaseModel):
    id: int
    invoice_id: int
    amount: float
    method: PaymentMethod
    reference: Optional[str] = None
    notes: Optional[str] = None
    paid_at: datetime
    proof_filename: Optional[str] = None

    class Config:
        from_attributes = True
