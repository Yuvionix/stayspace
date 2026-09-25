from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class TenantProfileUpdate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    age: Optional[int] = Field(default=None, ge=16, le=100)
    origin_city: Optional[str] = None
    permanent_address: Optional[str] = None
    current_address: Optional[str] = None
    purpose_of_stay: Optional[str] = None
    occupation: Optional[str] = None
    is_student: bool = False
    college_name: Optional[str] = None
    course: Optional[str] = None
    year_of_study: Optional[str] = None
    is_employed: bool = False
    employer_name: Optional[str] = None
    designation: Optional[str] = None
    office_address: Optional[str] = None
    guardian_name: Optional[str] = None
    guardian_phone: Optional[str] = None


class TenantProfileOut(TenantProfileUpdate):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True