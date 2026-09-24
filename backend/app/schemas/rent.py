from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from app.models.rent import InvoiceStatus, PaymentMethod


class RentInvoiceOut(BaseModel):
    id: int
    lease_id: int
    period: str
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
    period: str  # "2026-11"
    due_day: int = 5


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

    class Config:
        from_attributes = True
