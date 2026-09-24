from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.invitation import InvitationStatus


class InvitationCreate(BaseModel):
    name: str
    email: str
    unit_id: int
    monthly_rent: Optional[float] = None


class InvitationOut(BaseModel):
    id: int
    token: str
    name: str
    email: str
    unit_id: int
    monthly_rent: Optional[float] = None
    status: InvitationStatus
    created_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True


class InvitationAccept(BaseModel):
    password: str
