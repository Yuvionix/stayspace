from datetime import datetime

from pydantic import BaseModel

from app.models.complaint import ComplaintCategory, ComplaintUrgency, ComplaintStatus


class ComplaintCreate(BaseModel):
    text: str


class ComplaintOut(BaseModel):
    id: int
    member_id: int
    text: str
    category: ComplaintCategory
    urgency: ComplaintUrgency
    status: ComplaintStatus
    created_at: datetime

    class Config:
        from_attributes = True
