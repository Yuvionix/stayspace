from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.deposit import RefundStatus


class DepositRecordOut(BaseModel):
    id: int
    lease_id: int
    amount: float
    received_at: datetime
    method: str
    refund_status: RefundStatus

    class Config:
        from_attributes = True


class SettlementCompute(BaseModel):
    outstanding_rent: float = 0
    damage_deductions: float = 0
    deduction_notes: Optional[str] = None


class SettlementOut(BaseModel):
    id: int
    deposit_record_id: int
    deposit_amount: float
    outstanding_rent: float
    damage_deductions: float
    deduction_notes: Optional[str] = None
    refund_amount: float
    finalized: bool
    finalized_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
