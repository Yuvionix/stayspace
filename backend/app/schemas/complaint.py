from datetime import datetime

from pydantic import BaseModel

from app.models.complaint import ComplaintCategory, ComplaintUrgency, ComplaintStatus


class ComplaintCreate(BaseModel):
    text: str
    lease_id: int | None = None


class ComplaintOut(BaseModel):
    id: int
    member_id: int
    text: str
    category: ComplaintCategory
    urgency: ComplaintUrgency
    status: ComplaintStatus
    created_at: datetime
    lease_id: int | None = None
    unit_number: str | None = None
    property_name: str | None = None
    renter_name: str | None = None
    renter_email: str | None = None

    class Config:
        from_attributes = True
