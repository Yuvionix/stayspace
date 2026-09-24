from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from app.models.lease import LeaseStatus


class LeaseCreate(BaseModel):
    unit_id: int
    bed_id: Optional[int] = None
    tenant_id: int
    start_date: date
    end_date: Optional[date] = None
    monthly_rent: float
    deposit_amount: float = 0
    notice_period_days: int = 30


class LeaseOut(BaseModel):
    id: int
    unit_id: int
    bed_id: Optional[int] = None
    tenant_id: int
    start_date: date
    end_date: Optional[date] = None
    monthly_rent: float
    deposit_amount: float
    notice_period_days: int
    status: LeaseStatus
    created_at: datetime
    move_out_requested_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class LeaseStatusUpdate(BaseModel):
    status: LeaseStatus
