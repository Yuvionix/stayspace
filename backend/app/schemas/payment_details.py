from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class PaymentDetailsUpsert(BaseModel):
    account_holder_name: str
    bank_name: str
    account_number: str
    ifsc_code: str
    upi_id: Optional[str] = None


class PaymentDetailsOut(BaseModel):
    account_holder_name: str
    bank_name: str
    account_number: str
    ifsc_code: str
    upi_id: Optional[str] = None
    updated_at: datetime

    class Config:
        from_attributes = True
